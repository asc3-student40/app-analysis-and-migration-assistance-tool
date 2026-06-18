Some integration observations:

- ride-service is central to everything
- pricing could either be standalone or partially embedded (not always clear)

Notifications:
- always triggered externally via notification-service
- seems decoupled from main flow

Kafka:
- used for publishing ride-related events
- consumers not clearly documented

User validation:
- handled by user-service
- but some validation logic might exist inside ride-service too

Tech differences across services suggest polyglot architecture:
- Spring Boot (Java)
- FastAPI (Python)
- Node.js services

Infra repo includes:
- Kubernetes manifests
- Terraform configs
- AWS provider setup

Unclear whether all services follow same deployment pattern.

``