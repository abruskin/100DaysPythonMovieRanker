from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.fields.numeric import FloatField
from wtforms.fields.simple import TextAreaField
from wtforms.validators import DataRequired
import requests as r

app = Flask(__name__)
app.config['SECRET_KEY'] = ''
Bootstrap5(app)

# CREATE DB
class Base(DeclarativeBase):
  pass
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///movies.sqlite3"
db = SQLAlchemy(model_class=Base)
db.init_app(app)

class Movies(db.Model):
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    title: Mapped[str]=mapped_column(String(250), unique=True)
    year: Mapped[int]=mapped_column(Integer, nullable=False)
    description: Mapped[str]=mapped_column(String(500), nullable=False)
    rating: Mapped[float]=mapped_column(Float, nullable=True)
    ranking: Mapped[int]=mapped_column(Integer, nullable=True)
    review: Mapped[str]=mapped_column(String(500), nullable=True)
    img_url: Mapped[str]=mapped_column(String(500), nullable=False )

with app.app_context():
    db.create_all()

# with app.app_context():
    # new_movie = Movies(
    #     title="Phone Booth",
    #     year=2002,
    #     description="Publicist Stuart Shepard finds himself trapped in a phone booth, pinned down by an extortionist's sniper rifle. Unable to leave or receive outside help, Stuart's negotiation with the caller leads to a jaw-dropping climax.",
    #     rating=7.3,
    #     ranking=10,
    #     review="My favourite character was the caller.",
    #     img_url="https://image.tmdb.org/t/p/w500/tjrX2oWRCM3Tvarz38zlZM7Uc10.jpg"
    # )
    # db.session.add(new_movie)
    # db.session.commit()

    # second_movie = Movies(
    #     title="Avatar The Way of Water",
    #     year=2022,
    #     description="Set more than a decade after the events of the first film, learn the story of the Sully family (Jake, Neytiri, and their kids), the trouble that follows them, the lengths they go to keep each other safe, the battles they fight to stay alive, and the tragedies they endure.",
    #     rating=7.3,
    #     ranking=9,
    #     review="I liked the water.",
    #     img_url="https://image.tmdb.org/t/p/w500/t6HIqrRAclMCA60NsSmeqe9RmNV.jpg"
    # )
    # db.session.add(second_movie)
    # db.session.commit()
api_read_access_token=""
api_key=""



class AddMovieForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired()])
    submit = SubmitField("Submit")

class EditMovieForm(FlaskForm):
    rating = FloatField('Rating', validators=[DataRequired()])
    review = TextAreaField('Your review', validators=[DataRequired()] )
    submit= SubmitField('Submit')

@app.route("/")
def home():
    result = db.session.execute(db.select(Movies).order_by(Movies.rating))
    all_movies = result.scalars().all()  # convert ScalarResult to Python List

    for i in range(len(all_movies)):
        all_movies[i].ranking = len(all_movies) - i
    db.session.commit()

    return render_template("index.html", movies=all_movies)

@app.route("/edit/<title>", methods=["GET", "POST"])
def edit(title):
    movie=db.session.execute(db.select(Movies).where(Movies.title==title)).scalar()
    form = EditMovieForm()
    if form.validate_on_submit():
        with app.app_context():
            movie_to_update=db.session.execute(db.select(Movies).where(Movies.title==title)).scalar()
            movie_to_update.rating = form.rating.data
            movie_to_update.review = form.review.data
            db.session.commit()
            return redirect(url_for('home'))
    return render_template('edit.html', form=form, movie=movie)

@app.route("/delete/<title>")
def delete(title):
    with app.app_context():
        movie = db.session.execute(db.select(Movies).where(Movies.title == title)).scalar()
        db.session.delete(movie)
        db.session.commit()
    return redirect(url_for('home'))

@app.route("/add", methods=["GET", "POST"])
def add():
    form = AddMovieForm()
    if form.validate_on_submit():
        with app.app_context():
            movie_title=form.title.data
            print(movie_title)
            search_url_base="https://api.themoviedb.org/3/search/movie?query="
            movie_title = movie_title.replace(" ", "+")
            header={"Authorization" : f"Bearer {api_read_access_token}"}
            response = r.get(f"{search_url_base}{movie_title}", headers=header)
            print(response)
            print(response.text)
            data = response.json()["results"]
            return render_template('select.html', options=data)
    return render_template('add.html', form=form)

@app.route("/select", methods=["GET"])
def select(results):
    return render_template('select.html', results)

@app.route("/add/<id>", methods=["GET"])
def addMovie(id):

    url=f"https://api.themoviedb.org/3/movie/{id}"
    header = {"Authorization": f"Bearer {api_read_access_token}"}
    response = r.get(url=url, headers=header)

    data=response.json()
    title=data["title"]
    year=data["release_date"]
    description=data["overview"]
    img_url=data["poster_path"]

    with app.app_context():
        movie_to_add=Movies(
            title=title,
            year=year,
            description=description,
            img_url=f"https://image.tmdb.org/t/p/w500{img_url}"
        )
        db.session.add(movie_to_add)
        db.session.commit()

    return redirect(url_for('edit', title=title))



if __name__ == '__main__':
    app.run(debug=True)
