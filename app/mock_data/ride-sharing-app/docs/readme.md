# Ride Sharing Platform

This system powers a distributed ride-sharing application where users can request rides, drivers can accept them, and pricing is dynamically calculated.

The platform is composed of multiple services, each handling a specific responsibility like ride orchestration, user management, pricing, and notifications.

The ride service seems to be the central piece handling ride lifecycle including creation, assignment, and completion.

User validation and profile management are handled separately, though ride flows depend on it heavily.

Pricing appears to be computed dynamically based on ride parameters. It might involve distance, time, and dynamic surge conditions.

Notifications are triggered throughout the ride lifecycle. These include confirmations, cancellations, and trip updates.

There is a mix of technologies across services:
- Some services use Java (Spring-based APIs)
- Others rely on Python (FastAPI-based services)
- Some functionality is implemented in Node.js, especially for async processing

Frontend seems React-based (varies slightly between services).

The system uses PostgreSQL in most places, but user-related data might be handled differently (possibly MongoDB in some cases).

Docker is used for containerization, and deployments are likely handled on cloud infrastructure (AWS).

CI/CD pipelines are set up using GitHub Actions.

Testing frameworks vary across services (JUnit, Pytest, Jest etc).

There may be event-driven interactions, possibly involving Kafka, though not entirely clear.

``