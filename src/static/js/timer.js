const timer = document.getElementById("timer");
let secondsLeft = parseInt(timer.dataset.seconds);

function showTime() {
    const minutes = Math.floor(secondsLeft / 60);
    const seconds = secondsLeft % 60;
    timer.textContent = minutes + ":" + String(seconds).padStart(2, "0");

    if (secondsLeft <= 0) {
        timer.textContent = "Time is up - please submit";
        const inputs = document.querySelectorAll("#quiz-form input");
        for (const input of inputs) {
            input.disabled = true;
        }
        return;
    }

    secondsLeft = secondsLeft - 1;
    setTimeout(showTime, 1000);
}

showTime();