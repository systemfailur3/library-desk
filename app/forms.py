from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    NumberRange,
    Optional,
    ValidationError,
)

from app import db
from app.models import User


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(3, 64)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Sign in")

class RegisterForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(3, 64)])
    email = StringField("E-mail", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=8, message="Password must be at least 8 characters long.")],
    )
    password2 = PasswordField(
        "Repeat password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Sign up")

    def validate_username(self, field):
        if db.session.query(User).filter_by(username=field.data).first():
            raise ValidationError("This username is already taken.")

    def validate_email(self, field):
        if db.session.query(User).filter_by(email=field.data).first():
            raise ValidationError("An account with this e-mail already exists.")

class ChangePasswordForm(FlaskForm):
    old_password = PasswordField("Current password", validators=[DataRequired()])
    new_password = PasswordField(
        "New password",
        validators=[DataRequired(), Length(min=8)],
    )
    new_password2 = PasswordField(
        "Repeat new password",
        validators=[DataRequired(), EqualTo("new_password")],
    )
    submit = SubmitField("Change password")

class BookForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    author = StringField("Author", validators=[DataRequired(), Length(max=120)])
    isbn = StringField("ISBN", validators=[Optional(), Length(max=20)])
    year = IntegerField(
        "Year",
        validators=[Optional(), NumberRange(min=1450, max=2100)],
    )
    category_id = SelectField("Category", coerce=int, validators=[Optional()])
    copies_total = IntegerField(
        "Copies",
        validators=[DataRequired(), NumberRange(min=1, max=999)],
    )
    submit = SubmitField("Save")

class CategoryForm(FlaskForm):
    name = StringField("Category name", validators=[DataRequired(), Length(max=80)])
    submit = SubmitField("Save")

class RegisterLoanForm(FlaskForm):

    username = StringField("Reader username", validators=[DataRequired()])
    book_id = IntegerField("Book ID", validators=[DataRequired()])
    submit = SubmitField("Check out")
