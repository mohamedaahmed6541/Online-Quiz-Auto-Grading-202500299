const form = document.getElementById("quiz-form");
const saveStatus = document.getElementById("save-status");
const attemptId = form.dataset.attempt;

const questions = document.querySelectorAll(".question");

for (const question of questions) {
    question.addEventListener("change", function () {
        const questionId = question.dataset.question;
        const data = new FormData();
        data.append("question_id", questionId);

        const checked = question.querySelectorAll("input:checked");
        for (const input of checked) {
            data.append("option_ids", input.value);
        }

        saveStatus.textContent = "Saving...";
        fetch("/attempts/" + attemptId + "/save", { method: "POST", body: data })
            .then(function (response) {
                if (response.ok) {
                    saveStatus.textContent = "Answer saved automatically";
                } else {
                    return response.text().then(function (message) {
                        saveStatus.textContent = "Not saved: " + message;
                    });
                }
            })
            .catch(function () {
                saveStatus.textContent = "Not saved: no connection";
            });
    });
}