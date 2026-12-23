from streamlit.testing.v1 import AppTest


def test_dashboard():
    app = AppTest.from_file("app.py", default_timeout=20).run()
    assert not app.exception
    assert len(app.dataframe[-1].value) == 37
    app.checkbox[0].check().run()
    assert len(app.dataframe[-1].value) == 5
    app.slider[0].set_value(97).run()
    assert app.dataframe[-1].value["Score flag"].sum() == 5
    app.radio[0].set_value("Inspect a run").run()
    assert not app.exception
    assert app.selectbox[0].value == "enhanced5-2.pdf"
    assert len(app.dataframe[0].value) == 8
    app.selectbox[0].select("source5.pdf").run()
    assert app.dataframe[0].value["Match"].eq("Yes").all()
    app.radio[0].set_value("Validate JSON").run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 8
    app.text_area[0].input("invalid").run()
    assert app.error and not app.exception
