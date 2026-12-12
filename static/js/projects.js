// Project actions use session authentication and the CSRF cookie from Django.
document.addEventListener("DOMContentLoaded", () => {
  function bindAction(button, path, onSuccess) {
    if (!button) return;
    button.addEventListener("click", async () => {
      button.disabled = true;
      try {
        const response = await fetch(path, {
          method: "POST",
          headers: { "X-CSRFToken": window.getCookie("csrftoken") || "" },
        });
        if (response.redirected) {
          window.location.assign(response.url);
          return;
        }
        const data = await response.json();
        if (!response.ok || data.status !== "ok") {
          throw new Error(data.message || "Не удалось выполнить действие");
        }
        onSuccess(data);
      } catch (error) {
        window.toast(error.message, { type: "error" });
      } finally {
        button.disabled = false;
      }
    });
  }

  const complete = document.getElementById("complete-project-btn");
  bindAction(complete, "/projects/" + complete?.dataset.id + "/complete/", () => {
    document.querySelector(".project-status-black").textContent = "Закрыт";
    complete.remove();
    window.toast("Проект завершён");
  });

  const participate = document.getElementById("participate-btn");
  bindAction(participate, "/projects/" + participate?.dataset.project + "/toggle-participate/",
    ({ participant }) => {
      participate.textContent = participant ? "Отказаться от участия" : "Участвовать";
      if (!participant && document.querySelector(".project-status-black")?.textContent.trim() === "Закрыт") {
        participate.remove();
      }
    });
});
