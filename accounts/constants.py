PATIENT_GROUP_NAME = "Patients"
DOCTOR_GROUP_NAME = "Doctors"

GROUP_PERMISSIONS = {
    PATIENT_GROUP_NAME: {
        ("appointments", "appointment"): ["view", "add", "change", "delete"],
        ("appointments", "review"): ["view", "add", "change", "delete"],
        ("specialists", "doctor"): ["view"],
        ("specialists", "service"): ["view"],
        ("specialists", "department"): ["view"],
    },
    DOCTOR_GROUP_NAME: {
        ("specialists", "doctor"): ["view", "add", "change", "delete"],
        ("specialists", "service"): ["view"],
        ("specialists", "department"): ["view"],
        ("appointments", "appointment"): ["view"],
        ("appointments", "review"): ["view"],
    },
}
