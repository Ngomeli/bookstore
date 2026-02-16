from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError
import os

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///books.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret")  # for flash messages

db = SQLAlchemy(app)

# ---------- Model ----------
class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    author = db.Column(db.String(120), nullable=False)
    year = db.Column(db.Integer, nullable=True)
    isbn = db.Column(db.String(40), nullable=True)

    def to_dict(self):
        return dict(id=self.id, title=self.title, author=self.author, year=self.year, isbn=self.isbn)

# Create the DB/table on first run
with app.app_context():
    db.create_all()

# ---------- HTML Views ----------
@app.get("/")
def home():
    return redirect(url_for("list_books"))

@app.get("/books")
def list_books():
    books = Book.query.order_by(Book.id.desc()).all()
    return render_template("index.html", books=books)

@app.post("/books")
def create_book():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    year = request.form.get("year", "").strip()
    isbn = request.form.get("isbn", "").strip()

    if not title or not author:
        flash("Title and Author are required.", "error")
        return redirect(url_for("list_books"))

    try:
        year_val = int(year) if year else None
    except ValueError:
        flash("Year must be a number.", "error")
        return redirect(url_for("list_books"))

    try:
        book = Book(title=title, author=author, year=year_val, isbn=isbn or None)
        db.session.add(book)
        db.session.commit()
        flash("Book added successfully!", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"Database error: {e}", "error")

    return redirect(url_for("list_books"))

@app.get("/books/<int:book_id>/edit")
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    return render_template("edit.html", book=book)

@app.post("/books/<int:book_id>/update")
def update_book(book_id):
    book = Book.query.get_or_404(book_id)
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    year = request.form.get("year", "").strip()
    isbn = request.form.get("isbn", "").strip()

    if not title or not author:
        flash("Title and Author are required.", "error")
        return redirect(url_for("edit_book", book_id=book_id))

    try:
        book.title = title
        book.author = author
        book.year = int(year) if year else None
        book.isbn = isbn or None
        db.session.commit()
        flash("Book updated successfully!", "success")
    except ValueError:
        db.session.rollback()
        flash("Year must be a number.", "error")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"Database error: {e}", "error")

    return redirect(url_for("list_books"))

@app.post("/books/<int:book_id>/delete")
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    try:
        db.session.delete(book)
        db.session.commit()
        flash("Book deleted successfully!", "success")
    except SQLAlchemyError as e:
        db.session.rollback()
        flash(f"Database error: {e}", "error")

    return redirect(url_for("list_books"))

# ---------- JSON API (optional) ----------
@app.get("/api/books")
def api_list_books():
    books = Book.query.all()
    return jsonify([b.to_dict() for b in books])

@app.post("/api/books")
def api_create_book():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    author = (data.get("author") or "").strip()
    if not title or not author:
        return jsonify({"error": "title and author are required"}), 400

    book = Book(
        title=title,
        author=author,
        year=data.get("year"),
        isbn=data.get("isbn"),
    )
    db.session.add(book)
    db.session.commit()
    return jsonify(book.to_dict()), 201

@app.get("/api/books/<int:book_id>")
def api_get_book(book_id):
    book = Book.query.get_or_404(book_id)
    return jsonify(book.to_dict())

@app.put("/api/books/<int:book_id>")
def api_update_book(book_id):
    book = Book.query.get_or_404(book_id)
    data = request.get_json(silent=True) or {}

    # Only update provided fields
    if "title" in data:
        if not data["title"]:
            return jsonify({"error": "title cannot be empty"}), 400
        book.title = data["title"]
    if "author" in data:
        if not data["author"]:
            return jsonify({"error": "author cannot be empty"}), 400
        book.author = data["author"]
    if "year" in data:
        y = data["year"]
        if y is not None and not isinstance(y, int):
            return jsonify({"error": "year must be an integer or null"}), 400
        book.year = y
    if "isbn" in data:
        book.isbn = data["isbn"] or None

    db.session.commit()
    return jsonify(book.to_dict())

@app.delete("/api/books/<int:book_id>")
def api_delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    return "", 204

if __name__ == "__main__":
    # Run with: python app.py
    app.run(debug=True)