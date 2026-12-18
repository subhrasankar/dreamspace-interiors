/**
 * DreamSpace Interiors - Client-Side Enhancements & Validation Helpers
 * Note: Server-side validation and authorization are always enforced in Flask.
 */

document.addEventListener("DOMContentLoaded", function () {
    // 1. Bootstrap client-side validation feedback on marked forms
    const validatedForms = document.querySelectorAll("form.needs-validation");
    validatedForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add("was-validated");
        });
    });

    // 2. Password confirmation live matching check
    const passwordPairs = document.querySelectorAll("[data-password-confirm]");
    passwordPairs.forEach(function (confirmInput) {
        const targetId = confirmInput.getAttribute("data-password-confirm");
        const primaryInput = document.getElementById(targetId);
        const feedbackEl = document.getElementById(confirmInput.id + "-match-feedback");

        if (!primaryInput) return;

        function checkMatch() {
            if (!confirmInput.value) {
                confirmInput.setCustomValidity("");
                if (feedbackEl) feedbackEl.textContent = "";
                return;
            }
            if (confirmInput.value !== primaryInput.value) {
                confirmInput.setCustomValidity("Passwords do not match.");
                if (feedbackEl) {
                    feedbackEl.textContent = "Passwords do not match.";
                    feedbackEl.className = "small text-danger mt-1";
                }
            } else {
                confirmInput.setCustomValidity("");
                if (feedbackEl) {
                    feedbackEl.textContent = "Passwords match.";
                    feedbackEl.className = "small text-success mt-1";
                }
            }
        }

        primaryInput.addEventListener("input", checkMatch);
        confirmInput.addEventListener("input", checkMatch);
    });

    // 3. Appointment date minimum enforcement & booked slot availability hint
    const apptDateInput = document.getElementById("appointment_date");
    const apptTimeSelect = document.getElementById("appointment_time");
    const slotHintEl = document.getElementById("slot-availability-hint");

    if (apptDateInput) {
        const todayIso = new Date().toISOString().split("T")[0];
        if (!apptDateInput.getAttribute("min")) {
            apptDateInput.setAttribute("min", todayIso);
        }

        function refreshSlotAvailability() {
            if (!apptTimeSelect) return;
            const rawMap = apptTimeSelect.getAttribute("data-taken-slots");
            if (!rawMap) return;

            let takenMap = {};
            try {
                takenMap = JSON.parse(rawMap);
            } catch (e) {
                return;
            }

            const selectedDate = apptDateInput.value;
            const takenForDate = takenMap[selectedDate] || [];

            Array.from(apptTimeSelect.options).forEach(function (opt) {
                if (!opt.dataset.baseLabel) {
                    opt.dataset.baseLabel = opt.textContent;
                }
                const isTaken = takenForDate.includes(opt.value);
                opt.disabled = isTaken;
                opt.textContent = isTaken ? opt.dataset.baseLabel + " (Reserved)" : opt.dataset.baseLabel;
            });

            if (apptTimeSelect.selectedOptions[0] && apptTimeSelect.selectedOptions[0].disabled) {
                const firstOpen = Array.from(apptTimeSelect.options).find(function (o) {
                    return !o.disabled;
                });
                if (firstOpen) {
                    apptTimeSelect.value = firstOpen.value;
                }
            }

            if (slotHintEl) {
                if (!selectedDate) {
                    slotHintEl.textContent = "Select a date to view open consultation times.";
                } else if (takenForDate.length === 0) {
                    slotHintEl.textContent = "All consultation time slots are currently open on this date.";
                } else if (takenForDate.length >= apptTimeSelect.options.length) {
                    slotHintEl.textContent = "All slots on this date are reserved. Please select another date.";
                } else {
                    slotHintEl.textContent = takenForDate.length + " slot(s) already reserved on this date.";
                }
            }
        }

        apptDateInput.addEventListener("change", refreshSlotAvailability);
        refreshSlotAvailability();
    }

    // 4. Confirmation prompt before destructive actions (e.g., service delete, appointment cancel)
    const confirmForms = document.querySelectorAll("form[data-confirm]");
    confirmForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const message = form.getAttribute("data-confirm") || "Are you sure you want to proceed?";
            if (!window.confirm(message)) {
                event.preventDefault();
            }
        });
    });

    // 5. Prevent accidental double-submit on booking & contact forms
    const singleSubmitForms = document.querySelectorAll("form[data-prevent-double-submit]");
    singleSubmitForms.forEach(function (form) {
        form.addEventListener("submit", function () {
            if (form.checkValidity()) {
                const submitBtn = form.querySelector("button[type='submit'], input[type='submit']");
                if (submitBtn) {
                    submitBtn.disabled = true;
                    if (submitBtn.tagName === "BUTTON") {
                        submitBtn.dataset.originalText = submitBtn.innerHTML;
                        submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Submitting...';
                    }
                }
            }
        });
    });
});
