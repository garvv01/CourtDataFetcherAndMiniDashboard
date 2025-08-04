from flask import Flask, render_template, redirect, url_for
from flask_wtf import FlaskForm
from wtforms import IntegerField, StringField, SubmitField
from wtforms.validators import DataRequired
from selenium import webdriver
from selenium.webdriver.common.by import By
import time
from flask_sqlalchemy import SQLAlchemy
from bs4 import BeautifulSoup
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///cases.db"
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY")

db = SQLAlchemy()
db.init_app(app)

class Case(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_link = db.Column(db.String(250), nullable=False)
    vs = db.Column(db.String(250), nullable=False)
    info = db.Column(db.String(250), nullable=False)

with app.app_context():
    print("Using database at:", os.path.abspath("cases.db"))
    db.create_all()

class CourtForm(FlaskForm):
    case_type = StringField('Case Type', validators=[DataRequired()])
    case_no = StringField('Case Number', validators=[DataRequired()])
    case_year = IntegerField('Case Year', validators=[DataRequired()])
    search = SubmitField('Search')

@app.route('/')
def home():
    all_cases = Case.query.all()
    return render_template("index.html", cases=all_cases)

@app.route('/search', methods=["GET", "POST"])
def search():
    form = CourtForm()
    if form.validate_on_submit():
        try:
            c_type = form.case_type.data
            c_number = form.case_no.data
            c_year = form.case_year.data
            driver = webdriver.Chrome()
            time.sleep(3)
            driver.get(url="https://delhihighcourt.nic.in")
            time.sleep(3)
            case_status = driver.find_element(By.CSS_SELECTOR,"#block-delhihighcourt-bannerimportantlink > div > ul > li:nth-child(3) > a")
            case_status.click()
            time.sleep(3)
            type = driver.find_element(By.ID, value="case_type")
            type.click()
            type.send_keys(f"{c_type}")
            type.click()
            number = driver.find_element(By.ID, value="case_number")
            number.click()
            number.send_keys(f"{c_number}")
            year = driver.find_element(By.ID, value="case_year")
            year.click()
            year.send_keys(f"{c_year}")
            year.click()
            time.sleep(5)
            submit = driver.find_element(By.ID, value="search")
            submit.click()
            time.sleep(3)
            for _ in range(2):
                driver.execute_script("window.scrollBy(0, 100);")
                time.sleep(0.2)
            html = driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            table = soup.find_all('td')
            vs = table[2].text.strip()
            info = table[3].text.strip()
            orders = driver.find_element(By.CSS_SELECTOR, value="#caseTable > tbody > tr > td:nth-child(2) > a:nth-child(5)")
            orders.click()
            time.sleep(5)
            html = driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            order_link_tag = soup.select_one("#caseTable > tbody > tr > td:nth-of-type(2) > a")
            if order_link_tag and order_link_tag.has_attr('href'):
                order_link = order_link_tag['href']
            with app.app_context():
                    new_case = Case(order_link=order_link, vs=vs, info=info)
                    db.session.add(new_case)
                    db.session.commit()
            driver.quit()
            return redirect(url_for("home"))
        except Exception as e:
            print("Error during scraping:", e)
            try:
                driver.quit()
            except:
                pass
            return render_template("search.html", form=form, error="Something went wrong!")
    return render_template("search.html", form=form)

if __name__ =='__main__':
    app.run(debug=True)