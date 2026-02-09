#!/usr/bin/env python3
"""
last30days API - Flask wrapper for N8N integration.

Run with: python api.py
Default port: 5050
"""

import os
import subprocess
import sys
from pathlib import Path

from flask import Flask, jsonify, request

app = Flask(__name__)

# Path to the main script
SCRIPT_DIR = Path(__file__).parent.parent / "scripts"
LAST30DAYS_SCRIPT = SCRIPT_DIR / "last30days.py"


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "ok", "service": "last30days-api"})


@app.route("/research", methods=["POST"])
def research():
    """
    Run last30days research on a topic.

    POST JSON body:
    {
        "topic": "prompting tips for Midjourney",
        "format": "compact",  // optional: compact|json|md|context
        "depth": "default",   // optional: quick|default|deep
        "sources": "auto"     // optional: auto|reddit|x|both
    }

    Returns:
    {
        "success": true,
        "topic": "...",
        "result": "... research output ..."
    }
    """
    try:
        data = request.get_json() or {}
        topic = data.get("topic", "").strip()

        if not topic:
            return jsonify({
                "success": False,
                "error": "Missing 'topic' in request body"
            }), 400

        # Build command
        emit_format = data.get("format", "compact")
        depth = data.get("depth", "default")
        sources = data.get("sources", "auto")

        cmd = [
            sys.executable,
            str(LAST30DAYS_SCRIPT),
            topic,
            f"--emit={emit_format}",
            f"--sources={sources}",
        ]

        if depth == "quick":
            cmd.append("--quick")
        elif depth == "deep":
            cmd.append("--deep")

        # Run the script
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
            cwd=str(SCRIPT_DIR.parent),
        )

        if result.returncode != 0:
            return jsonify({
                "success": False,
                "topic": topic,
                "error": result.stderr or "Script failed",
                "stdout": result.stdout,
            }), 500

        return jsonify({
            "success": True,
            "topic": topic,
            "result": result.stdout,
        })

    except subprocess.TimeoutExpired:
        return jsonify({
            "success": False,
            "error": "Research timed out after 5 minutes"
        }), 504
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/research/with-synthesis", methods=["POST"])
def research_with_synthesis():
    """
    Run research and return both raw results and a synthesis prompt.

    This endpoint returns the research + a ready-to-use prompt for Claude
    that you can send to the Anthropic API node in N8N.

    POST JSON body:
    {
        "topic": "prompting tips for Midjourney",
        "format": "compact",
        "depth": "default"
    }

    Returns:
    {
        "success": true,
        "topic": "...",
        "research": "... raw research output ...",
        "synthesis_prompt": "... prompt to send to Claude API ..."
    }
    """
    try:
        data = request.get_json() or {}
        topic = data.get("topic", "").strip()

        if not topic:
            return jsonify({
                "success": False,
                "error": "Missing 'topic' in request body"
            }), 400

        # Build command
        depth = data.get("depth", "default")
        sources = data.get("sources", "auto")

        cmd = [
            sys.executable,
            str(LAST30DAYS_SCRIPT),
            topic,
            "--emit=compact",
            f"--sources={sources}",
        ]

        if depth == "quick":
            cmd.append("--quick")
        elif depth == "deep":
            cmd.append("--deep")

        # Run the script
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
            cwd=str(SCRIPT_DIR.parent),
        )

        if result.returncode != 0:
            return jsonify({
                "success": False,
                "topic": topic,
                "error": result.stderr or "Script failed",
            }), 500

        research_output = result.stdout

        # Build synthesis prompt for Claude
        synthesis_prompt = f"""You are a research synthesizer. Analyze the following research about "{topic}" and provide:

1. *Key Insights* (3-5 bullet points) - What are people actually saying/recommending?
2. *Top Recommendations* - If applicable, what specific tools/techniques/approaches are most mentioned?
3. *Trends* - Any patterns or emerging trends in the discussions?
4. *Actionable Takeaways* - What should the user do with this information?

FORMATTING RULES (strict):
- This will be displayed in Telegram, which only supports basic Markdown.
- Use *single asterisks* for bold section titles. NEVER use ** or # or ## or ### or ####.
- Use • for bullet points, not -.
- Keep paragraphs short (2-3 sentences max).
- No tables, no code blocks, no links.
- Keep total response under 3000 characters.

Keep your response concise and actionable. Focus on what's most valuable from the community discussions.

---

RESEARCH DATA:

{research_output}

---

Provide your synthesis now:"""

        return jsonify({
            "success": True,
            "topic": topic,
            "research": research_output,
            "synthesis_prompt": synthesis_prompt,
        })

    except subprocess.TimeoutExpired:
        return jsonify({
            "success": False,
            "error": "Research timed out after 5 minutes"
        }), 504
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    debug = os.environ.get("DEBUG", "false").lower() == "true"

    print(f"Starting last30days API on port {port}...")
    print(f"Script path: {LAST30DAYS_SCRIPT}")

    app.run(host="0.0.0.0", port=port, debug=debug)
