# AGENTS.md — Engineering Standards and Project Development Guidelines

## 1. Purpose

This file defines the permanent engineering standards for this repository.

Codex must refer to this file whenever it creates, modifies, reviews, tests, or refactors code in this project.

The objective is to build a production-minded, maintainable application and a professional SDET automation framework using industry best practices.

The project covers:

- Frontend development
- Backend development and API design
- UI automation
- API automation
- Database testing
- Performance testing
- Security testing
- Test architecture and reporting
- Docker and containerization
- Kubernetes and orchestration
- CI/CD and DevOps

These standards apply to all current and future modules.

---

# 2. General Engineering Principles

Follow these principles for all development.

1. Write clean, readable, maintainable code.
2. Follow separation of concerns.
3. Apply SOLID principles where appropriate.
4. Follow DRY (Don't Repeat Yourself).
5. Follow KISS (Keep It Simple).
6. Avoid unnecessary complexity and overengineering.
7. Prefer reusable components and functions.
8. Use meaningful names for files, classes, functions and variables.
9. Keep functions and classes focused on a single responsibility.
10. Handle errors explicitly.
11. Validate inputs at appropriate boundaries.
12. Never hardcode credentials, passwords, API keys or secrets.
13. Use configuration and environment variables for environment-specific values.
14. Avoid unnecessary dependencies.
15. Follow the conventions of the language and framework being used.
16. Document non-obvious logic and important architectural decisions.
17. Do not introduce a new library or framework without a good reason.
18. Preserve existing functionality when modifying code.
19. Avoid breaking changes unless explicitly required.
20. Prefer deterministic and reproducible implementations.

### Implementation workflow

When asked to implement a feature:

1. Understand the requirement and expected behaviour.
2. Inspect the relevant existing files.
3. Identify reusable components and existing patterns.
4. Implement the requested functionality.
5. Follow the standards in this document.
6. Run relevant tests and checks.
7. Fix issues introduced by the changes.
8. Summarize the implementation.

Do not repeat a complete repository architecture review unless specifically requested.

For normal, clearly defined development tasks, proceed with implementation rather than repeatedly asking for approval.

Ask questions only when requirements are ambiguous, a decision could materially affect architecture, or a potentially destructive change is required.

---

# 3. Frontend Development Best Practices

Apply these standards to HTML, CSS, JavaScript and any frontend framework introduced in the future.

## 3.1 Architecture

- Keep presentation, business logic and data handling separate.
- Use modular and reusable components.
- Avoid placing all application logic inside one large file.
- Maintain a predictable folder structure.
- Avoid unnecessary global variables.
- Use reusable utility functions.
- Keep application state manageable and predictable.
- Avoid tightly coupling UI elements with business logic.

## 3.2 HTML

- Use semantic HTML5 elements.
- Maintain a logical heading hierarchy.
- Use appropriate form elements.
- Associate labels with their inputs.
- Use accessible button names and descriptions.
- Use unique and meaningful element IDs.
- Avoid unnecessary nested elements.
- Ensure correct HTML structure and closing tags.
- Use appropriate ARIA attributes when native HTML semantics are insufficient.

## 3.3 CSS

- Follow consistent naming conventions.
- Use reusable CSS classes.
- Avoid excessive inline styling.
- Avoid unnecessary `!important`.
- Use CSS variables for reusable design values.
- Maintain consistent spacing, typography and colours.
- Use Flexbox and CSS Grid appropriately.
- Build responsive layouts.
- Avoid duplicated CSS rules.
- Keep styles organized by component or section.
- Ensure forms, tables, modals and navigation work across screen sizes.

## 3.4 JavaScript

- Prefer `const` and `let`; avoid `var`.
- Use clear function and variable names.
- Prefer small reusable functions.
- Avoid deeply nested conditional logic.
- Use appropriate array methods.
- Use async/await for asynchronous operations.
- Handle rejected promises and runtime errors.
- Validate user input.
- Avoid unsafe DOM manipulation.
- Prefer `textContent` for plain text rendering.
- Sanitize and safely handle untrusted content.
- Avoid unnecessary direct DOM updates.
- Keep event handling organized.
- Avoid memory leaks from unmanaged event listeners.
- Avoid race conditions in asynchronous operations.

## 3.5 UI/UX

- Maintain consistent layouts and interactions.
- Provide useful loading indicators.
- Display meaningful validation messages.
- Provide clear empty states.
- Handle error states gracefully.
- Prevent accidental duplicate submissions where appropriate.
- Provide confirmation for destructive actions.
- Maintain keyboard accessibility.
- Use appropriate focus management in dialogs and modals.
- Ensure adequate colour contrast.
- Make navigation intuitive.
- Avoid unnecessary animations.

## 3.6 Frontend security

- Prevent Cross-Site Scripting (XSS).
- Never insert untrusted input directly into `innerHTML`.
- Validate user-controlled data.
- Avoid exposing sensitive information in browser code.
- Do not store secrets in frontend JavaScript.
- Use secure authentication and session practices when authentication is introduced.
- Follow appropriate Content Security Policy practices when applicable.

---

# 4. Backend Development Best Practices

These standards apply when backend services or APIs are introduced.

## 4.1 Architecture

- Use a layered architecture.
- Separate routes/controllers, business logic, data access and models.
- Keep business rules out of route handlers.
- Use reusable service classes and functions.
- Keep database access separate from business logic.
- Avoid circular dependencies.
- Maintain clear module boundaries.
- Use dependency injection where appropriate.

A typical backend structure:

```text
backend/
├── app/
│   ├── routes/
│   ├── controllers/
│   ├── services/
│   ├── models/
│   ├── repositories/
│   ├── schemas/
│   ├── middleware/
│   ├── config/
│   └── utils/
├── tests/
├── requirements.txt
└── README.md
```

Adapt this structure to the selected backend framework rather than introducing empty or unnecessary layers.

## 4.2 API design

- Follow REST principles where appropriate.
- Use meaningful resource-based URLs.
- Use correct HTTP methods.
- Return appropriate HTTP status codes.
- Use consistent JSON response structures.
- Validate request parameters and payloads.
- Implement pagination for large collections.
- Support filtering and sorting where required.
- Provide meaningful error responses.
- Version APIs when necessary.
- Document API contracts.
- Avoid exposing internal stack traces to clients.

## 4.3 Error handling

- Handle expected errors explicitly.
- Use centralized exception handling where supported.
- Return consistent error responses.
- Log errors with useful contextual information.
- Avoid exposing secrets or sensitive information in logs.
- Never silently ignore unexpected exceptions.

## 4.4 Database development

When a database is introduced:

- Use appropriate relational or document data modelling.
- Define primary and foreign keys where applicable.
- Apply suitable indexes.
- Avoid unnecessary duplicate data.
- Use transactions for operations requiring consistency.
- Use parameterized queries or safe ORM methods.
- Prevent SQL injection.
- Maintain database migrations.
- Avoid hardcoded database credentials.
- Use connection pooling where appropriate.
- Handle database connection failures.
- Validate data integrity.

## 4.5 Backend security

- Apply authentication and authorization correctly.
- Follow least-privilege principles.
- Hash passwords using appropriate password-hashing algorithms.
- Protect sensitive endpoints.
- Validate and sanitize inputs.
- Protect against SQL injection.
- Protect against insecure direct object references.
- Apply rate limiting where appropriate.
- Secure cookies and sessions.
- Use HTTPS in deployed environments.
- Keep secrets outside source code.
- Use supported and maintained dependencies.

---

# 5. UI Automation Best Practices

Primary automation stack:

- Python
- Playwright
- Pytest
- Pytest-BDD
- Gherkin
- Page Object Model

## 5.1 Automation architecture

Use a maintainable layered structure:

```text
test/
├── features/
├── step_definitions/
├── pages/
├── fixtures/
├── test_data/
├── utilities/
├── api_tests/
├── ui_tests/
├── reports/
├── screenshots/
├── videos/
└── traces/
```

Keep the existing repository structure where practical. Introduce new folders only when they provide a clear organizational benefit.

## 5.2 Page Object Model

- Maintain locators inside page objects.
- Keep reusable page interactions inside page objects.
- Avoid duplicating locators across test files.
- Keep page objects focused on a specific page or component.
- Use reusable methods for common interactions.
- Keep business assertions in tests or step definitions where appropriate.
- Avoid placing entire test scenarios inside page objects.
- Use clear method names describing user actions.

## 5.3 Playwright locator strategy

Prefer locators in this order when suitable:

1. `get_by_role()`
2. `get_by_label()`
3. `get_by_placeholder()`
4. `get_by_text()`
5. `get_by_test_id()`
6. CSS selectors
7. XPath only when necessary

Additional rules:

- Prefer stable locators.
- Avoid brittle selectors based on DOM position.
- Avoid unnecessary XPath.
- Avoid arbitrary sleeps.
- Use Playwright auto-waiting.
- Use web-first assertions.
- Handle dynamic elements correctly.
- Verify actual user-visible behaviour.
- Avoid checking only whether an element exists when visibility or functionality is required.

## 5.4 Test design

- Follow Arrange, Act and Assert.
- Keep tests independent.
- Avoid test execution-order dependencies.
- Use fixtures for setup and teardown.
- Use appropriate fixture scopes.
- Parameterize repetitive scenarios.
- Use meaningful test names.
- Keep test data separate from test logic.
- Cover positive, negative and boundary cases.
- Test realistic business workflows.
- Avoid unnecessary duplication.
- Ensure cleanup after tests.

## 5.5 BDD and Gherkin

- Write scenarios in business-readable language.
- Use Given, When and Then appropriately.
- Keep scenarios focused on one business outcome.
- Avoid implementation details in feature files.
- Avoid overly long scenarios.
- Reuse step definitions where meaningful.
- Avoid ambiguous step definitions.
- Keep UI interactions in page objects.
- Use scenario outlines for suitable data-driven scenarios.

## 5.6 Synchronization

- Prefer Playwright's automatic waiting.
- Use explicit condition-based waits when necessary.
- Avoid `time.sleep()`.
- Avoid fixed timeout-based synchronization.
- Wait for meaningful application states.
- Handle loading indicators and asynchronous rendering.
- Ensure tests do not race against background updates.

## 5.7 Browser and test configuration

- Support headed and headless execution.
- Keep browser configuration centralized.
- Support Chromium, Firefox and WebKit when required.
- Configure browser context isolation.
- Configure base URLs through environment variables or centralized settings.
- Avoid hardcoded environment-specific URLs.
- Configure timeouts consistently.
- Keep CI execution compatible with headless mode.

## 5.8 Failure diagnostics

Where practical, configure:

- Screenshot on failure.
- Playwright trace on failure.
- Video recording when useful.
- Pytest HTML reports.
- Structured logging.
- Clear assertion messages.

Save generated artifacts in their designated folders.

---

# 6. API Automation Best Practices

Use Python Requests and Pytest for API automation unless the project has a justified reason to use another tool.

## 6.1 API framework

- Create a reusable API client.
- Centralize HTTP request methods.
- Centralize base URL and configuration.
- Use reusable authentication handling.
- Configure connection and request timeouts.
- Handle HTTP errors appropriately.
- Keep API tests separate from UI tests.
- Keep request payloads in test data where appropriate.

## 6.2 API test coverage

Cover:

- GET
- POST
- PUT
- PATCH
- DELETE
- HTTP status codes.
- Response body.
- Response headers.
- JSON schema.
- Data types.
- Required fields.
- Optional fields.
- Authentication.
- Authorization.
- Invalid payloads.
- Missing parameters.
- Boundary conditions.
- Error handling.
- Timeout behaviour.

## 6.3 API test design

- Validate actual business requirements.
- Verify response status and response content.
- Avoid validating only status codes.
- Use parameterization for similar test cases.
- Keep tests independent.
- Avoid relying on public APIs for critical deterministic regression tests.
- Use controlled test data when possible.
- Avoid exposing tokens or credentials in reports.

## 6.4 API security testing

Where applicable, test for:

- Broken authentication.
- Broken authorization.
- Unauthorized resource access.
- SQL injection.
- Input validation failures.
- Sensitive information exposure.
- Rate-limiting issues.
- Incorrect access control.

Only conduct security tests in environments where testing is authorized.

---

# 7. Database and Data Testing

When database functionality is introduced, include appropriate database testing.

Cover:

- CRUD operations.
- Data integrity.
- Referential integrity.
- Null handling.
- Duplicate records.
- Data type validation.
- Transaction handling.
- Stored procedures, if applicable.
- Data migration validation.
- UI-to-database consistency.
- API-to-database consistency.

Use independent test data and cleanup strategies.

Do not assume the current static EGMA application has a database.

---

# 8. Performance Testing

Use suitable performance testing tools such as K6 or JMeter when required.

Follow these principles:

- Define performance requirements before testing.
- Establish baseline performance.
- Identify critical business transactions.
- Simulate realistic user behaviour.
- Use appropriate virtual-user and ramp-up models.
- Measure response times.
- Measure throughput.
- Measure error rates.
- Monitor resource utilization.
- Identify bottlenecks.
- Separate load, stress, spike and endurance testing.
- Document test environment and limitations.

Do not invent performance thresholds. Obtain them from requirements or clearly identify them as proposed targets.

---

# 9. Security Engineering Best Practices

Apply security principles across the application and infrastructure.

- Never commit credentials.
- Use environment variables or secret managers.
- Apply least privilege.
- Validate all external input.
- Avoid logging sensitive information.
- Use secure communication.
- Keep dependencies updated.
- Review dependency vulnerabilities.
- Follow secure authentication and authorization practices.
- Apply appropriate security headers.
- Restrict access to administrative functions.
- Use secure file handling.
