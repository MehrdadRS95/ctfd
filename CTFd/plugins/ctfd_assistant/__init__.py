# CTFd/plugins/ctfd_assistant/__init__.py
from flask import Blueprint, request, abort, jsonify, Response, stream_with_context
from sqlalchemy.orm.attributes import get_history

from CTFd.plugins import register_plugin_assets_directory
from CTFd.utils.decorators import ratelimit, authed_only
from .models import db, AssistantSession, AssistantMessage, HintEvent
from CTFd.models import Challenges

from .utils import render_prompt

bp = Blueprint("assistant", __name__, url_prefix="/plugins/assistant")


def load(app):
    app.register_blueprint(bp)
    register_plugin_assets_directory(app, base_path="/plugins/assistant/assets")  # js/css
    with app.app_context():
        db.create_all()  # or Alembic


@bp.route("/v1/session/<int:challenge_id>", methods=["POST"])
@authed_only
def open_session(challenge_id):
    user = request.user
    chal = Challenges.query.get_or_404(challenge_id)
    s = AssistantSession.query.filter_by(user_id=user.id,
                                         team_id=getattr(user, "team_id", None),
                                         challenge_id=challenge_id).first()
    if not s:
        s = AssistantSession(user_id=user.id, team_id=getattr(user, "team_id", None),
                             challenge_id=challenge_id, model="gpt-4o-mini",
                             system_prompt=render_prompt(chal))
        db.session.add(s);
        db.session.commit()
    return jsonify({"session_id": s.id})


@bp.route("/v1/session/<int:session_id>/message", methods=["POST"])
@authed_only
@ratelimit(method="POST", limit=10, interval=60)  # simple throttle
def send_message(session_id):
    data = request.get_json(force=True)
    text = (data or {}).get("content", "").strip()
    if not text: abort(400)
    s = AssistantSession.query.get_or_404(session_id)

    # Save user msg
    um = AssistantMessage(session_id=s.id, role="user", content=text)
    db.session.add(um);
    db.session.commit()

    # Call your LLM here (OpenAI, vLLM, etc.). Pseudocode:
    reply = llm_complete(system=s.system_prompt, history=get_history(s), user_msg=text)

    # Flag-leak guard (very naive example)
    if "CTF{" in reply or "flag{" in reply:
        reply = "I can't reveal the flag. Let's try a hint instead."

    am = AssistantMessage(session_id=s.id, role="assistant", content=reply)
    db.session.add(am);
    db.session.commit()
    return jsonify({"reply": reply})
