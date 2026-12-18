const tabAttemptId = document.getElementById("quiz-form").dataset.attempt;

document.addEventListener("visibilitychange", function () {
    const data = new FormData();
    if (document.hidden) {
        data.append("event", "left");
    } else {
        data.append("event", "returned");
    }
    fetch("/attempts/" + tabAttemptId + "/tab", { method: "POST", body: data });
});