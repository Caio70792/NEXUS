# NEXUS

**AI-powered Discord server builder and assistant**, developed in Python with discord.py.

NEXUS helps administrators plan and configure Discord communities using natural-language requests. It generates an editable server layout preview before making changes.

## Features

- **`/criarservidor`** — generate a server structure plan from a description.
- **Editable previews** — review and request changes before creating channels and roles.
- **Organized categories** — information and rules first, then community, topic-specific areas, support, and staff.
- **Roles and permissions** — create roles with colors and a restricted set of permissions.
- **Private staff areas** — restrict visibility of specified channels.
- **Welcome messages** — configure automatic greetings for new members.
- **`/ia`** — chat with a configured AI provider through Discord.

NEXUS configures **an existing Discord server**. It cannot create a new Discord guild. It does not automatically remove existing channels or roles.

## Requirements

- Python 3.10 or later
- A Discord application and bot token
- A Groq API key (or a compatible OpenAI-style chat completions endpoint)
- Permissions to manage channels and roles in the server

## Quick start

1. Clone the repository:
   ```bash
   git clone https://github.com/Caio70792/NEXUS.git
   cd NEXUS
   ```
2. Install the dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and configure `DISCORD_TOKEN` and `AI_API_KEY`. Never commit your `.env`.
4. In the Discord Developer Portal, enable **Server Members Intent** under the bot's privileged gateway intents.
5. Invite the bot with the `bot` and `applications.commands` scopes, and grant the required permissions.
6. Run `python main.py`, or use `iniciar.bat` on Windows.

## Commands

| Command | Purpose |
| --- | --- |
| `/ia` | Ask the AI assistant a question |
| `/criarservidor` | Generate, edit, preview and confirm a Discord server layout |

## Configuration

The included `.env.example` contains the environment variable names and safe placeholder values. The app uses `AI_BASE_URL` for an OpenAI-compatible chat completions API, with Groq configured by default.

The server builder can generate a fallback structure if the AI service is not configured. Discord and API permissions still apply.

## Limitations

- This project is a developing open-source tool; test it on a server where you have permission to configure roles and channels.
- Discord role hierarchy and permission checks can prevent certain changes.
- If an error occurs while creating a structure, previously created items remain and may need manual review.
- Do not treat generated server configurations as a replacement for reviewing permissions.

## License

MIT — see [LICENSE](LICENSE).

Maintained on GitHub by **[Caio70792](https://github.com/Caio70792)**.
