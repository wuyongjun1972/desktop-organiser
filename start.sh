#!/usr/bin/env bash
# =============================================================================
# start.sh — One-command launcher for desktop-organiser
# =============================================================================
#
# Usage:
#   ./start.sh
#
# What this script does:
#   1. Checks that Python 3 is available
#   2. Checks that port 8765 is free (fails with a helpful message if not)
#   3. Starts the Python server in the background
#   4. Waits 1 second for the server to initialise
#   5. Opens the dashboard in your default browser
#
# To stop the server when you're done:
#   pkill -f "python3.*server.py"
#
# =============================================================================

# Resolve the directory that contains this script, so the launcher works
# regardless of what directory you run it from.
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

PORT=8765

# --- Check Python 3 is available ---
if ! command -v python3 &>/dev/null; then
  echo ""
  echo "❌  Python 3 not found."
  echo "    Please install Python 3 from https://www.python.org"
  echo "    or via Homebrew: brew install python3"
  echo ""
  exit 1
fi

# --- Check that the port is free ---
# lsof -i :<port> exits 0 if the port is in use, 1 if it is free.
if lsof -i ":$PORT" &>/dev/null; then
  echo ""
  echo "⚠️   Port $PORT is already in use."
  echo ""
  echo "    The desktop-organiser server may already be running."
  echo "    Try opening http://localhost:$PORT in your browser."
  echo ""
  echo "    Or stop the existing server and try again:"
  echo "    pkill -f \"python3.*server.py\""
  echo ""
  exit 1
fi

# --- Start the Python server in the background ---
echo ""
echo "🚀  Starting desktop-organiser server on port $PORT..."
python3 "$SCRIPT_DIR/server.py" &
SERVER_PID=$!

# --- Wait for the server to be ready ---
# Give it up to 5 seconds, checking each second.
MAX_WAIT=5
WAITED=0
until lsof -i ":$PORT" &>/dev/null || [ $WAITED -ge $MAX_WAIT ]; do
  sleep 1
  WAITED=$((WAITED + 1))
done

if ! lsof -i ":$PORT" &>/dev/null; then
  echo ""
  echo "❌  Server did not start within $MAX_WAIT seconds."
  echo "    Check for errors above or try running manually:"
  echo "    python3 $SCRIPT_DIR/server.py"
  echo ""
  kill $SERVER_PID 2>/dev/null
  exit 1
fi

# --- Open the dashboard in the default browser ---
echo "✅  Server running (PID $SERVER_PID)"
echo "🌐  Opening http://localhost:$PORT ..."
echo ""
open "http://localhost:$PORT"

echo "    Press Ctrl+C in this terminal to stop the server,"
echo "    or run: pkill -f \"python3.*server.py\""
echo ""

# Keep the script alive so Ctrl+C here also kills the server gracefully.
# If the user closes this terminal, the server continues running in the background.
wait $SERVER_PID
