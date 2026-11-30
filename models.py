from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

suite_cases = db.Table(
    "suite_cases",
    db.Column("suite_id", db.Integer, db.ForeignKey("test_suite.id", ondelete="CASCADE"), primary_key=True),
    db.Column("case_id", db.Integer, db.ForeignKey("test_case.id", ondelete="CASCADE"), primary_key=True),
)

class TestCase(db.Model):
    __tablename__ = "test_case"
    id = db.Column(db.Integer, primary_key=True)
    module = db.Column(db.String(50))
    title = db.Column(db.String(200), nullable=False)
    steps = db.Column(db.Text)
    expected_result = db.Column(db.Text)
    priority = db.Column(db.String(10), default="medium")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class TestSuite(db.Model):
    __tablename__ = "test_suite"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    cases = db.relationship("TestCase", secondary=suite_cases, backref="suites")

class TestRun(db.Model):
    __tablename__ = "test_run"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200))
    suite_id = db.Column(db.Integer, db.ForeignKey("test_suite.id", ondelete="SET NULL"))
    suite = db.relationship("TestSuite")
    status = db.Column(db.String(20), default="in_progress")
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    results = db.relationship("TestResult", backref="run", cascade="all, delete-orphan")

    @property
    def counters(self):
        c = {"passed": 0, "failed": 0, "blocked": 0, "not_run": 0}
        for r in self.results:
            c[r.status] = c.get(r.status, 0) + 1
        return c

class TestResult(db.Model):
    __tablename__ = "test_result"
    id = db.Column(db.Integer, primary_key=True)
    run_id = db.Column(db.Integer, db.ForeignKey("test_run.id", ondelete="CASCADE"))
    case_id = db.Column(db.Integer, db.ForeignKey("test_case.id", ondelete="CASCADE"))
    case = db.relationship("TestCase")
    status = db.Column(db.String(20), default="not_run")
    comment = db.Column(db.Text)
    executed_at = db.Column(db.DateTime)