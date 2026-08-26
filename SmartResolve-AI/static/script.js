// ============================================================
// AI COMPLAINT ANALYSIS
// ============================================================

function analyzeComplaint() {

    const complaint =
        document.getElementById("complaintText").value.trim();


    if (complaint.length === 0) {

        alert(
            "Please enter your complaint first."
        );

        return;
    }


    fetch("/analyze", {

        method: "POST",

        headers: {
            "Content-Type":
            "application/json"
        },

        body: JSON.stringify({
            complaint: complaint
        })

    })

    .then(response => response.json())

    .then(data => {

        if (!data.success) {

            alert(data.message);

            return;
        }


        document.getElementById(
            "resultCategory"
        ).textContent =
            data.category;


        document.getElementById(
            "resultPriority"
        ).textContent =
            data.priority;


        document.getElementById(
            "resultDepartment"
        ).textContent =
            data.department;


        document.getElementById(
            "analysisResult"
        ).style.display = "block";

    })

    .catch(error => {

        console.error(error);

        alert(
            "Unable to analyze complaint."
        );

    });

}


// ============================================================
// SUBMIT COMPLAINT
// ============================================================

document
    .getElementById("complaintForm")
    .addEventListener("submit", function(event) {

        event.preventDefault();


        const formData =
            new FormData(this);


        fetch("/submit", {

            method: "POST",

            body: formData

        })

        .then(response => response.json())

        .then(data => {

            if (!data.success) {

                alert(data.message);

                return;
            }


            document.getElementById(
                "successMessage"
            ).innerHTML = `

                ✅ Complaint submitted successfully!

                <br><br>

                <strong>
                    Complaint ID:
                </strong>
                #${data.complaint_id}

                <br>

                <strong>
                    Category:
                </strong>
                ${data.category}

                <br>

                <strong>
                    Priority:
                </strong>
                ${data.priority}

                <br>

                <strong>
                    Department:
                </strong>
                ${data.department}

            `;


            document.getElementById(
                "analysisResult"
            ).style.display = "none";


            document
                .getElementById("complaintForm")
                .reset();


            window.scrollTo({
                top:
                document
                    .getElementById("successMessage")
                    .offsetTop - 100,

                behavior: "smooth"
            });

        })

        .catch(error => {

            console.error(error);

            alert(
                "Something went wrong."
            );

        });

    });