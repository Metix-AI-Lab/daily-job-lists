"""Public identity shared by the Metix AI job directories."""

NAME = "Metix AI"
WEBSITE = "https://metix.ai/"
LOGO_LIGHT = WEBSITE + "assets/img/metix-logo.png"
LOGO_DARK = WEBSITE + "assets/img/metix-logo-white.png"
CREDIT = f"Curated by [{NAME}]({WEBSITE})."
WORDMARK = (
    f'<a href="{WEBSITE}"><picture>'
    f'<source media="(prefers-color-scheme: dark)" srcset="{LOGO_DARK}">'
    f'<img src="{LOGO_LIGHT}" alt="{NAME}" width="150">'
    '</picture></a>'
)
