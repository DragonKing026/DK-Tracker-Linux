"""The package and its metadata agree with each other (Plan 4): version, licence, ids, commands.

A Flatpak mistake here shows up only after a release — a wrong Exec or version in the store —
so the files are checked together on every test run.
"""

import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import dk_tracker

ROOT = Path(__file__).resolve().parents[1]
APP_ID = "io.github.dragonking026.DK-Tracker-Linux"
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def metainfo() -> ET.Element:
    return ET.parse(ROOT / "data" / f"{APP_ID}.metainfo.xml").getroot()


def desktop_entry() -> dict[str, str]:
    lines = (ROOT / "data" / f"{APP_ID}.desktop").read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line)


def test_version_is_the_same_everywhere():
    """No literal version here: a release changes pyproject.toml, __init__.py and MetaInfo, not the tests."""
    newest = metainfo().find("releases/release").get("version")
    assert PYPROJECT["version"] == dk_tracker.__version__ == newest


def test_licence_is_gpl():
    """A desktop app: AGPL's network clause does not apply, so GPL (0064; the company may relicense later)."""
    assert PYPROJECT["license"] == "GPL-3.0-or-later"
    licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert licence.lstrip().startswith("GNU GENERAL PUBLIC LICENSE")


# -- Task 2: MetaInfo and the desktop entry ----------------------------------------


def test_metainfo_release_and_licence_match_the_package():
    root = metainfo()
    assert root.find("releases/release").get("version") == dk_tracker.__version__
    assert root.findtext("project_license") == PYPROJECT["license"]


def test_metainfo_names_the_app_in_both_languages():
    root = metainfo()
    assert root.findtext("id") == APP_ID
    assert root.findtext("name") == "DK Tracker"
    summaries = {s.get(LANG, "en"): s.text for s in root.findall("summary")}
    assert set(summaries) == {"en", "pl"}
    assert root.find("launchable").text == f"{APP_ID}.desktop"


def test_screenshot_points_to_a_file_in_this_repository():
    image = metainfo().findtext("screenshots/screenshot/image")
    prefix = "https://raw.githubusercontent.com/DragonKing026/DK-Tracker-Linux/main/"
    assert image.startswith(prefix)
    assert (ROOT / image.removeprefix(prefix)).is_file()


def test_desktop_entry_starts_the_installed_command():
    entry = desktop_entry()
    assert entry["Exec"] == "dk-tracker"
    assert "dk-tracker" in PYPROJECT["scripts"]
    assert entry["Icon"] == APP_ID
    assert entry["Name"] == "DK Tracker"


# -- Task 3: the Flatpak manifest --------------------------------------------------


def manifest() -> dict:
    import yaml

    return yaml.safe_load((ROOT / "flatpak" / f"{APP_ID}.yml").read_text(encoding="utf-8"))


def test_manifest_carries_qt_on_a_runtime_without_qt():
    """ADR-0008: a runtime update must not touch the Qt PySide6 binds to."""
    data = manifest()
    assert data["id"] == APP_ID
    assert (data["runtime"], data["sdk"]) == ("org.freedesktop.Platform", "org.freedesktop.Sdk")
    assert "base" not in data


def module(name: str) -> dict:
    return next(m for m in manifest()["modules"] if isinstance(m, dict) and m["name"] == name)


def test_bundled_krb5_has_the_upstream_security_fixes():
    """Neither Dependabot nor the Qt guard watches this module; never go back below the fixed release."""
    import re

    from packaging.version import Version

    (source,) = module("krb5")["sources"]
    found = re.fullmatch(r"https://kerberos\.org/dist/krb5/([0-9.]+)/krb5-([0-9.]+)\.tar\.gz", source["url"])
    assert found is not None, source["url"]
    assert found.group(2).startswith(found.group(1) + ".")
    assert Version(found.group(2)) >= Version("1.22.5")


def test_bundled_pyside_and_qt_headers_are_one_version_within_pyproject():
    import re

    from packaging.requirements import Requirement

    wheels = {
        m.group(1): m.group(2)
        for source in module("pyside6")["sources"]
        if (
            m := re.search(
                r"/(shiboken6|pyside6_essentials)-([0-9.]+)-cp\d+-abi3-manylinux_[0-9_]+_x86_64\.whl$",
                source["url"],
            )
        )
    }
    assert set(wheels) == {"shiboken6", "pyside6_essentials"}
    (version,) = set(wheels.values())
    (ui,) = map(Requirement, PYPROJECT["optional-dependencies"]["ui"])
    assert ui.specifier.contains(version), (ui, version)
    qt = {re.search(r"/(\d+\.\d+\.\d+)-0-\d+qt", s["url"]).group(1) for s in module("qt-sdk")["sources"]}
    assert qt == {version}  # layer-shell-qt must link against exactly the bundled Qt


def test_layer_shell_finds_qt_in_the_bundled_python():
    import re

    opts = module("layer-shell-qt")["config-opts"]
    rpath = next(o for o in opts if o.startswith("-DCMAKE_INSTALL_RPATH="))
    assert re.fullmatch(r"-DCMAKE_INSTALL_RPATH=/app/lib/python3\.\d+/site-packages/PySide6/Qt/lib", rpath)
    assert rpath.split("=", 1)[1] in module("layer-shell-qt")["build-options"]["env"]["LD_LIBRARY_PATH"]


def test_permissions_are_exactly_those_of_the_specification():
    """Spec, section 8 — nothing more (no home directory, no session bus at large)."""
    assert set(manifest()["finish-args"]) == {
        "--share=network",
        "--share=ipc",
        "--socket=wayland",
        "--socket=fallback-x11",
        "--device=dri",
        "--talk-name=org.kde.StatusNotifierWatcher",
        "--talk-name=org.freedesktop.secrets",
    }


def test_autostart_runs_the_command_the_manifest_installs():
    from dk_tracker.ui.desktop_bridge import AUTOSTART_COMMAND

    assert manifest()["command"] == AUTOSTART_COMMAND[0] == "dk-tracker"


def test_bundled_python_libraries_satisfy_pyproject():
    import re

    import yaml
    from packaging.requirements import Requirement

    deps = yaml.safe_load((ROOT / "flatpak" / "python3-deps.yaml").read_text(encoding="utf-8"))
    wheels = {
        m.group(1).lower(): m.group(2)
        for module in deps["modules"]
        for source in module["sources"]
        if (m := re.search(r"/([A-Za-z0-9_]+)-([0-9][^-]*)-py3-none-any\.whl$", source["url"]))
    }
    for requirement in map(Requirement, PYPROJECT["dependencies"]):
        assert requirement.name in wheels, requirement.name
        version = wheels[requirement.name]
        assert requirement.specifier.contains(version), (requirement, version)
    assert "python3-deps.yaml" in manifest()["modules"]


def test_build_does_not_copy_the_virtualenv_or_git():
    app = module("dk-tracker")
    skipped = set(app["sources"][0]["skip"])
    assert {".venv", ".git"} <= skipped


# -- Task 6: GitHub Actions and the signing key ------------------------------------


def workflow(name: str) -> dict:
    import yaml

    return yaml.safe_load((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8"))


def test_release_builds_in_the_same_container_as_the_local_script():
    import re

    script = (ROOT / "flatpak" / "buduj.sh").read_text(encoding="utf-8")
    local_image = re.search(r"^IMAGE=(\S+)$", script, re.M).group(1)
    runtime = manifest()["runtime-version"]
    assert re.search(
        rf":freedesktop-{re.escape(runtime)}@sha256:[0-9a-f]{{64}}$", local_image
    )  # tag for people (the runtime's SDK), digest for the registry
    job = workflow("wydanie.yml")["jobs"]["flatpak"]
    assert job["container"]["image"] == local_image
    assert workflow("strona.yml")["jobs"]["strona"]["container"]["image"] == local_image
    for job_name, guard_job in workflow("straznik.yml")["jobs"].items():
        assert guard_job["container"]["image"] == local_image, job_name
    builder = next(step for step in job["steps"] if "flatpak-builder" in step.get("uses", ""))
    assert builder["with"]["manifest-path"] == f"flatpak/{APP_ID}.yml"


def test_release_runs_only_for_version_tags():
    triggers = workflow("wydanie.yml")[True]  # YAML 1.1 reads the key "on" as True
    assert triggers == {"push": {"tags": ["v*"]}, "workflow_dispatch": None}
    # Started by hand on a branch it must stop at the tag check, before the GPG key is imported.
    steps = workflow("wydanie.yml")["jobs"]["flatpak"]["steps"]
    tag_check = next(
        i for i, step in enumerate(steps) if '"v$version" != "$GITHUB_REF_NAME"' in step.get("run", "")
    )
    key = next(i for i, step in enumerate(steps) if "import-gpg" in step.get("uses", ""))
    assert tag_check < key


def test_new_version_on_main_is_tagged_only_after_the_tests():
    data = workflow("wydaj.yml")
    assert data[True] == {"push": {"branches": ["main"]}, "workflow_dispatch": None}
    assert data["permissions"] == {"contents": "read"}
    assert data["jobs"]["wersja"]["if"] == "github.ref == 'refs/heads/main'"
    assert data["jobs"]["testy"]["needs"] == "wersja"
    assert data["jobs"]["testy"]["if"] == "needs.wersja.outputs.wydaj == 'true'"
    assert data["jobs"]["testy"]["uses"] == "./.github/workflows/testy.yml"
    assert data["jobs"]["tag"]["needs"] == "testy"
    script = data["jobs"]["tag"]["steps"][-1]["run"]
    assert "strona.yml/runs?head_sha=$GITHUB_SHA" in script  # Pages keeps the first deployment of a commit
    assert 'gh workflow run wydanie.yml --ref "$tag"' in script


# -- Final review of Plan 4: release order, gates and permissions -------------------


def test_release_waits_for_the_tests():
    jobs = workflow("wydanie.yml")["jobs"]
    assert jobs["testy"]["uses"] == "./.github/workflows/testy.yml"
    assert "testy" in jobs["flatpak"]["needs"]
    assert "workflow_call" in workflow("testy.yml")[True]


def test_release_is_created_only_after_the_repository_is_on_pages():
    """A release pointing at a .flatpakref that is not online yet would install nothing."""
    jobs = workflow("wydanie.yml")["jobs"]
    assert set(jobs["pages"]["needs"]) == {"flatpak", "poswiadczenie"}
    assert "pages" in jobs["wydanie"]["needs"]
    assert not any("action-gh-release" in step.get("uses", "") for step in jobs["flatpak"]["steps"])


def test_only_the_jobs_that_need_them_get_write_permissions():
    data = workflow("wydanie.yml")
    assert data["permissions"] == {"contents": "read"}
    jobs = data["jobs"]
    assert jobs["pages"]["permissions"] == {"pages": "write", "id-token": "write"}
    assert jobs["wydanie"]["permissions"] == {"contents": "write"}
    assert jobs["poswiadczenie"]["permissions"] == {
        "contents": "read",
        "id-token": "write",
        "attestations": "write",
    }
    assert "permissions" not in jobs["flatpak"]  # the job holding the GPG key keeps read-only access


def test_build_does_not_copy_what_the_ci_action_leaves_in_the_checkout():
    app = next(m for m in manifest()["modules"] if isinstance(m, dict) and m["name"] == "dk-tracker")
    assert {"flatpak_app", "repo", "site", "dist"} <= set(app["sources"][0]["skip"])


def test_ci_enforces_core_coverage():
    """Spec 12.6: at least 90% of the core is covered by tests."""
    steps = workflow("testy.yml")["jobs"]["testy"]["steps"]
    command = next(step["run"] for step in steps if step.get("name", "").startswith("Testy"))
    assert "--cov=dk_tracker.core" in command and "--cov-fail-under=90" in command


def test_every_action_is_pinned_to_a_commit():
    """A moved tag must not change the code (the release job holds the GPG key); the repo requires it."""
    import re

    for name in ("testy.yml", "wydaj.yml", "wydanie.yml", "strona.yml"):
        for job in workflow(name)["jobs"].values():
            for step in job.get("steps", []):
                uses = step.get("uses", "")
                if uses:
                    assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", uses), uses


def test_page_update_republishes_only_the_repository_signed_with_the_committed_key():
    """strona.yml copies the online repository; a copy not signed with our key must stop the run."""
    job = workflow("strona.yml")["jobs"]["strona"]
    mirror = next(step["run"] for step in job["steps"] if step.get("name", "").startswith("Kopia"))
    assert "--gpg-import=flatpak/dk-tracker-repo.gpg" in mirror
    assert "gpg-verify-summary=true" in mirror and "--no-gpg-verify" not in mirror
    assert "pull --mirror" in mirror
    publish = next(step["run"] for step in job["steps"] if step.get("name", "").startswith("Repozytorium"))
    assert publish.startswith("flatpak/publikuj.sh repo site")


def test_page_update_and_release_never_deploy_at_the_same_time():
    assert workflow("strona.yml")["concurrency"]["group"] == workflow("wydanie.yml")["concurrency"]["group"]


def test_page_update_gets_write_access_only_where_it_deploys():
    data = workflow("strona.yml")
    assert data["permissions"] == {"contents": "read"}
    assert "permissions" not in data["jobs"]["strona"]  # the job holding the GPG key
    assert data["jobs"]["pages"]["permissions"] == {"pages": "write", "id-token": "write"}
    assert data["jobs"]["pages"]["needs"] == "strona"


# -- Task 8: the repository signing key (created for the first release) ------------


def test_repository_signing_key_is_public_only():
    """`gpg --export` writes binary, so the check reads the key packets instead of looking for text."""
    import subprocess

    key = ROOT / "flatpak" / "dk-tracker-repo.gpg"
    listing = subprocess.run(
        ["gpg", "--show-keys", "--with-colons", key], capture_output=True, text=True, check=True
    ).stdout.splitlines()
    kinds = {line.split(":")[0] for line in listing}
    assert "pub" in kinds
    assert not kinds & {"sec", "ssb"}


def test_the_package_ships_our_icon_not_the_kimai_logo():
    commands = next(m for m in manifest()["modules"] if isinstance(m, dict) and m["name"] == "dk-tracker")
    icon = next(line for line in commands["build-commands"] if "/icons/" in line)
    assert "dk-tracker.png" in icon and "kimai" not in icon
    assert not (ROOT / "src" / "dk_tracker" / "ui" / "assets" / "kimai.png").exists()


def test_a_release_keeps_the_earlier_releases():
    """Working releases stay; only faulty ones are removed, by hand (user's decision, 0067)."""
    steps = workflow("wydanie.yml")["jobs"]["wydanie"]["steps"]
    assert not any("gh release delete" in step.get("run", "") for step in steps)


def test_the_main_windows_qml_is_part_of_the_package():
    """Plan 5: `pip install .` in the Flatpak must carry the QML files, or the window is empty."""
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"][
        "package-data"
    ]
    assert data["dk_tracker.ui.main_window"] == ["qml/*.qml"]
    assert (ROOT / "src" / "dk_tracker" / "ui" / "main_window" / "qml" / "Main.qml").is_file()


def test_release_carries_a_provenance_bundle_named_for_scorecard():
    """Signed-Releases looks at asset names: <bundle>.sigstore.json counts as a signature."""
    jobs = workflow("wydanie.yml")["jobs"]
    assert jobs["poswiadczenie"]["needs"] == "flatpak"
    assert "poswiadczenie" in jobs["wydanie"]["needs"]
    release = next(step for step in jobs["wydanie"]["steps"] if "action-gh-release" in step.get("uses", ""))
    files = release["with"]["files"].split()
    assert any(name.endswith(".flatpak") for name in files)
    assert any(name.endswith(".flatpak.sigstore.json") for name in files)
