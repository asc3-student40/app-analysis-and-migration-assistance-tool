Architecture overview (rough notes):

- Requests originate from client apps (mobile/web) and go through an API Gateway layer
- Ride service acts as orchestrator:
    - Handles incoming ride requests
    - Coordinates with other services

Dependencies observed:

ride-service:
  - interacts with user-service for validation
  - calls pricing-service to calculate fare
  - triggers notification-service on state updates

User-service:
  - handles authentication and user profiles
  - seems to support multiple storage backends (Mongo + relational)

Pricing-service:
  - computes ride fare
  - likely uses Python-based APIs (FastAPI observed)
  - may apply surge pricing rules

Notification-service:
  - handles event-based messaging (email, SMS, push)
  - seems to rely on Kafka for asynchronous processing
  - Node.js stack is prominent here

Infra:
  - Kubernetes used for orchestration
  - Terraform manages infra provisioning
  - multiple AWS services used under the hood

Communication:
  - mostly REST between services
  - async messaging for notifications and events

Not sure if retry mechanisms are centralized or per service.