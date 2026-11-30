from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from sqlalchemy import func
from models import db, TestCase, TestSuite, TestRun, TestResult

app = Flask(__name__)
app.config["SECRET_KEY"] = "diploma-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://root:@localhost:3306/testmanager_db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)

@app.route("/")
def index():
    total_cases = TestCase.query.count()
    total_suites = TestSuite.query.count()
    total_runs = TestRun.query.count()
    last_runs = TestRun.query.order_by(TestRun.started_at.desc()).limit(5).all()
    return render_template("index.html", total_cases=total_cases, total_suites=total_suites, total_runs=total_runs, last_runs=last_runs)

@app.route("/cases")
def cases():
    items = TestCase.query.order_by(TestCase.created_at.desc()).all()
    return render_template("cases.html", cases=items)

@app.route("/cases/new", methods=["GET", "POST"])
def case_new():
    if request.method == "POST":
        c = TestCase(
            module=request.form.get("module"),
            title=request.form["title"],
            steps=request.form.get("steps"),
            expected_result=request.form.get("expected"),
            priority=request.form.get("priority", "medium")
        )
        db.session.add(c)
        db.session.commit()
        flash("Тест-кейс создан", "success")
        return redirect(url_for("cases"))
    return render_template("case_form.html", case=None)

@app.route("/cases/<int:cid>/delete", methods=["POST"])
def case_delete(cid):
    c = TestCase.query.get_or_404(cid)
    db.session.delete(c)
    db.session.commit()
    flash("Тест-кейс удалён", "warning")
    return redirect(url_for("cases"))

@app.route("/suites")
def suites():
    items = TestSuite.query.all()
    return render_template("suites.html", suites=items)

@app.route("/suites/new", methods=["GET", "POST"])
def suite_new():
    all_cases = TestCase.query.order_by(TestCase.title).all()
    if request.method == "POST":
        s = TestSuite(name=request.form["name"], description=request.form.get("description"))
        ids = request.form.getlist("case_ids", type=int)
        s.cases = TestCase.query.filter(TestCase.id.in_(ids)).all() if ids else []
        db.session.add(s)
        db.session.commit()
        flash("Набор создан", "success")
        return redirect(url_for("suites"))
    return render_template("suite_form.html", suite=None, all_cases=all_cases)

@app.route("/suites/<int:sid>/run", methods=["POST"])
def run_start(sid):
    s = TestSuite.query.get_or_404(sid)
    if not s.cases:
        flash("В наборе нет тест-кейсов", "danger")
        return redirect(url_for("suites"))
    run = TestRun(name=f"Запуск набора «{s.name}»", suite=s)
    db.session.add(run)
    db.session.flush()
    for case in s.cases:
        db.session.add(TestResult(run_id=run.id, case_id=case.id, status="not_run"))
    db.session.commit()
    return redirect(url_for("run_detail", rid=run.id))

@app.route("/runs")
def runs():
    items = TestRun.query.order_by(TestRun.started_at.desc()).all()
    return render_template("runs.html", runs=items)

@app.route("/runs/<int:rid>")
def run_detail(rid):
    run = TestRun.query.get_or_404(rid)
    return render_template("run.html", run=run)

@app.route("/runs/<int:rid>/result/<int:ridx>", methods=["POST"])
def run_set_result(rid, ridx):
    result = TestResult.query.filter_by(run_id=rid, case_id=ridx).first_or_404()
    result.status = request.form["status"]
    result.comment = request.form.get("comment")
    result.executed_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for("run_detail", rid=rid))

@app.route("/runs/<int:rid>/finish", methods=["POST"])
def run_finish(rid):
    run = TestRun.query.get_or_404(rid)
    run.status = "finished"
    db.session.commit()
    flash("Запуск завершён", "success")
    return redirect(url_for("run_detail", rid=rid))

@app.route("/stats")
def stats():
    rows = db.session.query(TestResult.status, func.count(TestResult.id)).group_by(TestResult.status).all()
    overall = {status: cnt for status, cnt in rows}
    total = sum(overall.values()) or 1
    pass_rate = round(overall.get("passed", 0) * 100 / total, 1)
    runs = TestRun.query.order_by(TestRun.started_at.desc()).limit(10).all()
    runs_data = [{"run": r, "counters": r.counters, "pass_rate": round(r.counters["passed"] * 100 / (sum(r.counters.values()) or 1), 1)} for r in runs]
    return render_template("stats.html", overall=overall, total=total, pass_rate=pass_rate, runs_data=runs_data)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)