# DreamSpace Interiors – Functional & Automated Testing Documentation

## Testing Strategy

The DreamSpace Interiors test suite (`tests/test_dreamspace.py`) uses `pytest` with an isolated Flask `TestingConfig` application (`sqlite:///:memory:`) and **CSRF protection enabled (`WTF_CSRF_ENABLED = True`)** so every form submission is validated end-to-end against real CSRF tokens, WTForms validators, SQLAlchemy ORM constraints, Flask-Login sessions, and role-based access controls.

## Scenario Coverage Matrix (30 Required Scenarios)

| # | Scenario | Automated Test / Verification |
|---|---|---|
| 1 | Customer registration with valid info | `test_customer_registration_valid_and_duplicate_email` |
| 2 | Registration using existing email | `test_customer_registration_valid_and_duplicate_email` |
| 3 | Customer login with valid credentials | `test_customer_login_valid_invalid_and_logout` |
| 4 | Login with incorrect password | `test_customer_login_valid_invalid_and_logout` |
| 5 | Customer logout | `test_customer_login_valid_invalid_and_logout` |
| 6 | Public service listing | `test_public_pages_services_and_responsive_semantics` |
| 7 | Service details | `test_public_pages_services_and_responsive_semantics` |
| 8 | Enquiry submission | `test_public_contact_enquiry_submission`, `test_customer_enquiry_history_and_profile_update` |
| 9 | Appointment booking | `test_appointment_booking_validation_and_conflict_prevention` |
| 10 | Invalid appointment date (past date) | `test_appointment_booking_validation_and_conflict_prevention` |
| 11 | Duplicate appointment slot handling | `test_appointment_booking_validation_and_conflict_prevention` |
| 12 | Customer appointment history | `test_appointment_booking_validation_and_conflict_prevention` |
| 13 | Customer enquiry history | `test_customer_enquiry_history_and_profile_update` |
| 14 | Customer profile update | `test_customer_enquiry_history_and_profile_update` |
| 15 | Administrator login | `test_admin_access_control_and_service_crud` |
| 16 | Administrator access control | `test_admin_access_control_and_service_crud` |
| 17 | Add service | `test_admin_access_control_and_service_crud` |
| 18 | View services | `test_admin_access_control_and_service_crud` |
| 19 | Update service | `test_admin_access_control_and_service_crud` |
| 20 | Delete service (hard delete & safe archive) | `test_admin_access_control_and_service_crud` |
| 21 | View customers | `test_admin_customers_enquiries_and_appointments_workflow` |
| 22 | Update enquiry status | `test_admin_customers_enquiries_and_appointments_workflow` |
| 23 | Administrator response to enquiry | `test_admin_customers_enquiries_and_appointments_workflow` |
| 24 | Confirm appointment | `test_admin_customers_enquiries_and_appointments_workflow` |
| 25 | Reject appointment | `test_admin_customers_enquiries_and_appointments_workflow` |
| 26 | Customer attempting admin pages (`403`) | `test_customer_cannot_access_admin_or_other_customers_data` |
| 27 | Customer accessing another customer's data (`403`) | `test_customer_cannot_access_admin_or_other_customers_data` |
| 28 | Database connectivity & URL normalization | `test_database_connectivity_and_seeded_services`, `test_postgres_url_normalization` |
| 29 | Form validation & CSRF enforcement | `test_registration_form_validation_and_csrf_protection` |
| 30 | Responsive semantic HTML5 verification | `test_public_pages_services_and_responsive_semantics` |

## Running Tests

```bash
pytest -v
```
