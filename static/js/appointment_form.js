const doctorSelect = document.getElementById("id_doctor");
const serviceSelect = document.getElementById("id_service");

function loadServices() {
    const doctorId = doctorSelect.value;
    const previous = serviceSelect.value;
    let matchedPrevious = false;

    serviceSelect.innerHTML = "";

    const placeholder = document.createElement("option");
    placeholder.value = "";
    placeholder.textContent = "Select a service";
    serviceSelect.appendChild(placeholder);

    if (!doctorId) {
        return;
    }

    fetch("/api/doctors/" + doctorId + "/")
        .then(function (response) {
            return response.json();
        })
        .then(function (data) {
            data.services.forEach(function (service) {
                const option = document.createElement("option");
                option.value = service.id;
                option.textContent = service.name;
                serviceSelect.appendChild(option);

                if (String(service.id) === previous) {
                    matchedPrevious = true;
                }
            });

            if (matchedPrevious) {
                serviceSelect.value = previous;
            }
        });
}

doctorSelect.addEventListener("change", loadServices);

if (doctorSelect.value) {
    loadServices();
}