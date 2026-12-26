"""Run against a local demo API. Creates and approves one synthetic incident."""

from streamlit.testing.v1 import AppTest

app = AppTest.from_file("../dashboard.py", default_timeout=90).run()


def check():
    assert not app.exception and not app.error, (list(app.exception), list(app.error))
    print(app.title[0].value, flush=True)


def press(label):
    next(b for b in app.button if b.label == label).click().run()
    check()


check()
press("New investigation")
press("Start investigation")
assert any(m.value == "Passed" for m in app.metric)
press("Review resolution")
press("Approve")
assert any("APPROVED" in t.value for t in app.text)
for page in ("Knowledge base", "Evaluation", "Overview"):
    app.radio(key="page").set_value(page).run()
    check()
