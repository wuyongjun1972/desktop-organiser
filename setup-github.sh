#!/usr/bin/env bash
# =============================================================================
# setup-github.sh — Connect this project to a GitHub remote repository
# =============================================================================
#
# Run this script AFTER creating a new (empty) repository on GitHub.
#
# Steps:
#   1. Go to https://github.com/new
#   2. Create a new empty repository (do NOT initialise with README or .gitignore)
#   3. Copy the repository URL (HTTPS or SSH)
#   4. Edit the GITHUB_URL variable below to your repository URL
#   5. Run: bash setup-github.sh
#
# =============================================================================

# ---- EDIT THIS LINE --------------------------------------------------------
GITHUB_URL="https://github.com/YOUR_USERNAME/desktop-organiser.git"
# ---- END EDIT --------------------------------------------------------------

# Validate that the user has edited the URL
if [[ "$GITHUB_URL" == *"YOUR_USERNAME"* ]]; then
  echo ""
  echo "❌  Please edit setup-github.sh first."
  echo "    Replace 'YOUR_USERNAME' with your actual GitHub username."
  echo ""
  echo "    Example:"
  echo "    GITHUB_URL=\"https://github.com/wilfredgoh/desktop-organiser.git\""
  echo ""
  exit 1
fi

echo ""
echo "🔗  Connecting to GitHub remote..."
echo "    URL: $GITHUB_URL"
echo ""

# Add the remote origin (fails gracefully if it already exists)
if git remote get-url origin &>/dev/null; then
  echo "⚠️   Remote 'origin' already exists. Updating URL..."
  git remote set-url origin "$GITHUB_URL"
else
  git remote add origin "$GITHUB_URL"
fi

# Ensure we are on the main branch
git branch -M main

# Push all commits and tags to the remote, setting upstream tracking
echo "🚀  Pushing to GitHub..."
git push -u origin main --tags

echo ""
echo "✅  Done! Your project is now on GitHub:"
echo "    $GITHUB_URL"
echo ""
echo "    Future pushes:"
echo "    git push"
echo ""
echo "    To clone this project elsewhere:"
echo "    git clone $GITHUB_URL"
echo ""
