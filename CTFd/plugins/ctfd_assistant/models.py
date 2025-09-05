from datetime import datetime

from CTFd.models import db, Users, Teams, Challenges


class AssistantSession(db.Model):
    __tablename__ = "assistant_sessions"
    id = db.Column(db.Integer, primary_key=True)

    # ownership/scope
    user_id = db.Column(db.Integer, db.ForeignKey(Users.id), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey(Teams.id), nullable=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey(Challenges.id), nullable=False)

    # snapshot/config
    model = db.Column(db.String(128))
    system_prompt = db.Column(db.Text)

    # metering/state
    hint_level = db.Column(db.Integer, default=0)
    tokens_used = db.Column(db.Integer, default=0)

    created = db.Column(db.DateTime, default=datetime.utcnow)
    updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # one session per (user/team, challenge)
    __table_args__ = (
        db.UniqueConstraint("user_id", "team_id", "challenge_id", name="uq_user_team_chal"),
    )

    # (optional) relationships for handy joins
    user = db.relationship(Users, lazy="select")
    team = db.relationship(Teams, lazy="select")
    challenge = db.relationship(Challenges, lazy="select")



class AssistantMessage(db.Model):
    __tablename__ = "assistant_messages"
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(
        db.Integer,
        db.ForeignKey(AssistantSession.id, ondelete="CASCADE"),
        nullable=False,
    )
    role    = db.Column(db.String(16), nullable=False)  # 'user' | 'assistant' | 'system'
    content = db.Column(db.Text, nullable=False)
    tokens  = db.Column(db.Integer, default=0)
    created = db.Column(db.DateTime, default=datetime.utcnow)

    session = db.relationship(AssistantSession, lazy="select")

# Useful index for history reads
db.Index(
    "ix_assistant_messages_session_created",
    AssistantMessage.session_id, AssistantMessage.created
)
