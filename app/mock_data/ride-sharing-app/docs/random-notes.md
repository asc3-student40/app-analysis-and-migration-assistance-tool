Flow (not final):

Client → API Gateway → ride-service

Before creating ride:
  ride-service checks with user-service

Fare calculation:
  ride-service → pricing-service

After ride created:
  notification-service sends updates

Events?

There was mention of Kafka being used somewhere for event publishing.
Mostly around ride status changes I think.

Tech observations:

- Java (Spring Boot?) used in core services (ride perhaps)
- Python services exist (pricing?)
- Node used for notifications (async heavy stuff)

DB:
- PostgreSQL everywhere mostly
- user-service might be using Mongo currently

Infra:
- everything containerized (Docker)
- Kubernetes deployment configs present in infra repo
- Terraform scripts define infra

Testing frameworks differ per service, no standardization.

Some services use GitHub Actions pipelines.