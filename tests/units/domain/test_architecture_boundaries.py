import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[3] / "src" / "github_auto_publish"
STDLIB_NAMES = set(getattr(__import__("sys"), "stdlib_module_names", set()))


def _iter_python_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.rglob("*.py") if p.is_file())


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module)
    return imports


def test_domain_depends_only_on_stdlib_and_domain() -> None:
    """Verify domain depends only on stdlib and domain."""
    domain_dir = SRC_ROOT / "domain"

    for path in _iter_python_files(domain_dir):
        for module in _imported_modules(path):
            top = module.split(".")[0]
            allowed = (
                module.startswith("github_auto_publish.domain") or top in STDLIB_NAMES
            )
            assert allowed, f"Domain file {path} imports forbidden {module}"


def test_application_does_not_depend_on_outer_layers() -> None:
    """Verify application does not depend on outer layers."""
    app_dir = SRC_ROOT / "application"
    forbidden = (
        "github_auto_publish.infrastructure",
        "github_auto_publish.presentation",
        "github_auto_publish.di",
    )

    for path in _iter_python_files(app_dir):
        for module in _imported_modules(path):
            assert not module.startswith(
                forbidden
            ), f"Application file {path} imports outer layer {module}"


def test_presentation_does_not_depend_on_infrastructure() -> None:
    """Verify presentation does not depend on infrastructure."""
    pres_dir = SRC_ROOT / "presentation"

    for path in _iter_python_files(pres_dir):
        for module in _imported_modules(path):
            assert not module.startswith(
                "github_auto_publish.infrastructure"
            ), f"Presentation file {path} imports infrastructure {module}"


def test_no_forbidden_packages_exist() -> None:
    """Verify no forbidden packages exist."""
    assert not (SRC_ROOT / "infrastructure" / "repositories").exists()
    assert not (SRC_ROOT / "application" / "services").exists()


def test_every_application_interface_has_infrastructure_adapter() -> None:
    """Verify every application interface has infrastructure adapter."""
    interface_dir = SRC_ROOT / "application" / "interfaces"
    service_dir = SRC_ROOT / "infrastructure" / "services"

    interface_names: set[str] = set()
    for path in _iter_python_files(interface_dir):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef) and node.name.startswith("I"):
                interface_names.add(node.name)

    implemented_bases: set[str] = set()
    for path in _iter_python_files(service_dir):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    if isinstance(base, ast.Name):
                        implemented_bases.add(base.id)

    assert interface_names
    assert interface_names.issubset(implemented_bases)


def test_every_handler_is_registered_with_mediator() -> None:
    """Verify every handler is decorated with @Mediator.register."""
    handler_names: set[str] = set()
    for sub in ("commands", "queries"):
        for path in _iter_python_files(SRC_ROOT / "application" / sub):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef) and node.name.endswith("Handler"):
                    handler_names.add(node.name)
                    decorators = [ast.unparse(d) for d in node.decorator_list]
                    assert (
                        "Mediator.register" in decorators
                    ), f"Handler {node.name} missing @Mediator.register"

    assert handler_names
