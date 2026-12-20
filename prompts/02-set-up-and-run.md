Set up and run the Chinni Lawn & Sprinkler Services app on this Windows machine.
1. Check that Python, Node.js LTS, and PostgreSQL are installed; if Node is missing, install it with winget.
2. Create the database ctss_digital, a backend virtual environment, and install requirements.
3. Read the DB password from the .env file I create. Never ask me to paste it into chat,
   and never print it in output.
4. Run `alembic upgrade head`, then verify the customer and request tables and sequences exist.
5. Start the backend on port 8000 and the frontend (npm install, then dev server) on port 5173.
6. Verify /api/health and a customers query work, then give me the URLs and the commands to restart both later.