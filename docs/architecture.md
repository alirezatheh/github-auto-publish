# Architecture

`github-auto-publish` follows Clean Architecture paired with an in-process CQRS mediator and `inject` dependency injection. Dependencies point strictly inward toward `domain/`.

---

## Layers
| Layer            | Path                                      | Responsibility                                                                                             | Allowed Dependencies                           |
|------------------|-------------------------------------------|------------------------------------------------------------------------------------------------------------|------------------------------------------------|
| Domain           | `src/github_auto_publish/domain/`         | Pure `SemanticVersion`, release models, exceptions, Keep a Changelog parser, and release-notes extraction. | Python standard library only.                  |
| Application      | `src/github_auto_publish/application/`    | `Mediator`, `PlanReleaseQuery`, `PublishReleaseCommand`, and abstract ports under `interfaces/`.           | `domain/`, `inject`, and own `application/`.   |
| Infrastructure   | `src/github_auto_publish/infrastructure/` | Concrete adapters: `GitHubReleaseService` (`httpx` REST + asset uploads) and `GitHubOutputService`.        | `domain/`, `application/`, external libraries. |
| Composition Root | `src/github_auto_publish/di.py`           | Wires `DIContainer`, `inject` bindings, `Mediator` handler registrations, and `override_dependencies`.     | All inner layers and adapters.                 |
| Presentation     | `src/github_auto_publish/presentation/`   | Public Python facade (`plan_release`, `publish_release`) and Typer CLI (`github-auto-publish`).            | `domain/`, `application/`, `di.py`, `typer`.   |

---

## Enforcement
AST tests in `tests/units/domain/test_architecture_boundaries.py` verify layer import boundaries, confirm zero `repositories/` or `application/services/` packages exist, confirm every `application/interfaces/` port has a concrete adapter in `infrastructure/services/`, and confirm every CQRS handler is registered in `di.register_handlers`.
