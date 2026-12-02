# Query PostgreSQL with VS Code Copilot and Microsoft MCP

A simple setup guide by **Dhinesh Tech Lab**. Connect a PostgreSQL database to Copilot and ask questions in plain English.

## 1. Prerequisites

- [VS Code](https://code.visualstudio.com/download) with GitHub Copilot installed and signed in. See the [Copilot setup guide](https://code.visualstudio.com/docs/setup/copilot) if needed.
- [Node.js LTS](https://nodejs.org/en/download), which includes npm and npx.
- A running [PostgreSQL](https://www.postgresql.org/download/) database and its host, port, database name, username, and password.

Open **Terminal → New Terminal** in VS Code and check:

```bash
node --version
npx --version
```

## 2. Add Microsoft's PostgreSQL MCP server

1. Open a project folder in VS Code.
2. Open the Command Palette:
   - **Windows / Linux:** `Ctrl + Shift + P`
   - **Mac:** `Cmd + Shift + P`
3. Run **MCP: Add Server**.
4. Select **Command (stdio)** and enter:

   ```bash
   npx -y @microsoft/postgres-mcp run
   ```

5. Enter **postgres** as the server name.
6. Choose **Global → Copilot Global**, if offered. For a project-specific setup, choose the workspace destination available in your version.
7. Review any server trust prompt to finish setup.

VS Code saves the configuration and launches the server when its tools are used. Menu names and configuration destinations can vary by VS Code version.

## 3. Save the database connection

Run the following commands in **Terminal → New Terminal**.

### Add a connection profile

```bash
npx -y @microsoft/postgres-mcp connection add local "host=localhost port=5432 dbname=YOUR_DATABASE user=YOUR_USERNAME"
```

Replace `YOUR_DATABASE` and `YOUR_USERNAME` with your database details. Change `localhost` and `5432` if needed.

**local** is the profile name. Use that same name in the following commands.

### Set the password

```bash
npx -y @microsoft/postgres-mcp connection set-password local
```

Enter the database password at the hidden prompt and press Enter. The password is saved in the operating system's credential store, such as Keychain on Mac.

### Check the saved profile

```bash
npx -y @microsoft/postgres-mcp connection list
```

This checks the saved profile. The next step verifies an actual database connection.

## 4. Ask Copilot a question

Open Copilot Chat with tools enabled. Make sure the PostgreSQL tools are available, then ask:

> Connect to my PostgreSQL profile named local and list the available tables.

Expand the tool calls to confirm that the database request succeeded. Then try:

> Explain the columns and relationships of TABLE_NAME.

> Show five sample rows from TABLE_NAME. Include the SQL you executed.

Replace `TABLE_NAME` with a table returned by your database. Copilot chooses the relevant tools from your question.

Example)
List the tables in my PostgreSQL database
Show me the 10 most bank accounts with high available balance from my PostgreSQL database
Get the number of postgres client connections

## 5. Remove a saved profile when needed

```bash
npx -y @microsoft/postgres-mcp connection remove local
```

Confirm if prompted, then check again:

```bash
npx -y @microsoft/postgres-mcp connection list
```

This removes the saved MCP connection profile; your PostgreSQL database remains unchanged.

## Official references

- [Microsoft PostgreSQL MCP](https://github.com/microsoft/postgres-mcp)
- [Connection and credential instructions](https://github.com/microsoft/postgres-mcp/blob/main/USAGE.md)
- [Add MCP servers in VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers)

