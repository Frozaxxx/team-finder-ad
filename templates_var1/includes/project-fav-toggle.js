<script>
    document.querySelectorAll(".project-fav-icon").forEach(button => {
        button.addEventListener("click", async () => {
            button.disabled = true;
            try {
                const response = await fetch("/projects/" + button.dataset.projectId + "/toggle-favorite/", {
                    method: "POST",
                    headers: { "X-CSRFToken": window.getCookie("csrftoken") || "" },
                });
                if (response.redirected) {
                    window.location.assign(response.url);
                    return;
                }
                if (!response.ok) throw new Error("Не удалось обновить избранное");
                const { favorited } = await response.json();
                button.classList.toggle("favorite", favorited);
                button.classList.toggle("not-favorite", !favorited);
                button.setAttribute("aria-pressed", String(favorited));

                if (!favorited && document.body.dataset.page === "favorites") {
                    const grid = button.closest(".projects-grid");
                    button.closest(".project-card").remove();
                    if (!grid.querySelector(".project-card")) {
                        grid.append(document.getElementById("empty-favorite-template").content.cloneNode(true));
                    }
                }
            } catch (error) {
                window.toast(error.message, { type: "error" });
            } finally {
                button.disabled = false;
            }
        });
    });
</script>
