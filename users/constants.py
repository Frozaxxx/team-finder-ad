USER_NAME_MAX_LENGTH = 124
ABOUT_MAX_LENGTH = 256
SKILL_NAME_MAX_LENGTH = 124

AVATAR_SIZE = 192
AVATAR_FONT_SIZE = 106
AVATAR_FONT = "static/fonts/Neue_Haas_Grotesk_Display_Pro_75_Bold.otf"
AVATAR_TEXT_COLOR = "#293340"
AVATAR_BACKGROUND_COLORS = ("#e6ddf1", "#d9e8e4", "#e7ebd8", "#f3e5da", "#dfe8f3")

USER_FILTERS = {
    "owners-of-favorite-projects": (
        "Авторы избранных проектов", "owned_projects__interested_users",
    ),
    "owners-of-participating-projects": (
        "Авторы проектов, в которых я участвую", "owned_projects__participants",
    ),
    "interested-in-my-projects": (
        "Пользователи, которым нравятся мои проекты", "favorites__owner",
    ),
    "participants-of-my-projects": (
        "Участники моих проектов", "participated_projects__owner",
    ),
}
