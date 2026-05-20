from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, SubmitField, BooleanField, IntegerField,
    FloatField, SelectField, TextAreaField, DateTimeLocalField, DateField,
    HiddenField, EmailField,
)
from wtforms.validators import (
    DataRequired, Email, EqualTo, Length, Optional, NumberRange, ValidationError,
)
from datetime import datetime

from .models import User


class LoginForm(FlaskForm):
    email = EmailField("E-mail", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired()])
    remember = BooleanField("Запомнить меня")
    submit = SubmitField("Войти")


class RegisterForm(FlaskForm):
    full_name = StringField("ФИО", validators=[DataRequired(), Length(2, 120)])
    email = EmailField("E-mail", validators=[DataRequired(), Email()])
    phone = StringField("Телефон", validators=[Optional(), Length(max=40)])
    license_number = StringField("Номер водительского удостоверения", validators=[Optional(), Length(max=40)])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(6, 64)])
    password2 = PasswordField("Повторите пароль", validators=[DataRequired(), EqualTo("password", "Пароли не совпадают")])
    submit = SubmitField("Зарегистрироваться")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data.lower().strip()).first():
            raise ValidationError("Пользователь с таким e-mail уже существует.")


class ProfileForm(FlaskForm):
    full_name = StringField("ФИО", validators=[DataRequired(), Length(2, 120)])
    phone = StringField("Телефон", validators=[Optional(), Length(max=40)])
    license_number = StringField("Номер водительского удостоверения", validators=[Optional(), Length(max=40)])
    new_password = PasswordField("Новый пароль", validators=[Optional(), Length(6, 64)])
    submit = SubmitField("Сохранить")


FUEL_CHOICES = [
    ("petrol", "Бензин"),
    ("diesel", "Дизель"),
    ("hybrid", "Гибрид"),
    ("electric", "Электро"),
    ("gas", "Газ"),
]
TRANSMISSION_CHOICES = [("automatic", "Автомат"), ("manual", "Механика"), ("robot", "Робот"), ("variator", "Вариатор")]
STATUS_CHOICES = [("available", "Доступен"), ("rented", "В аренде"), ("maintenance", "На обслуживании"), ("retired", "Списан")]


class CarForm(FlaskForm):
    brand = StringField("Марка", validators=[DataRequired(), Length(max=80)])
    model = StringField("Модель", validators=[DataRequired(), Length(max=80)])
    year = IntegerField("Год выпуска", validators=[DataRequired(), NumberRange(min=1990, max=2100)])
    plate_number = StringField("Гос. номер", validators=[DataRequired(), Length(max=20)])
    vin = StringField("VIN", validators=[Optional(), Length(max=40)])
    category_id = SelectField("Категория", coerce=int, validators=[DataRequired()])

    fuel_type = SelectField("Тип топлива", choices=FUEL_CHOICES, validators=[DataRequired()])
    engine_volume = FloatField("Объём двигателя (л)", validators=[Optional(), NumberRange(min=0)])
    fuel_consumption = FloatField("Расход (л/100 км или кВтч/100 км)", validators=[Optional(), NumberRange(min=0)])
    transmission = SelectField("КПП", choices=TRANSMISSION_CHOICES, validators=[DataRequired()])
    seats = IntegerField("Мест", validators=[DataRequired(), NumberRange(min=2, max=12)])
    color = StringField("Цвет", validators=[Optional(), Length(max=40)])

    price_per_hour = FloatField("Цена за час, ₸", validators=[DataRequired(), NumberRange(min=0)])
    price_per_day = FloatField("Цена за сутки, ₸", validators=[DataRequired(), NumberRange(min=0)])
    deposit = FloatField("Депозит, ₸", validators=[Optional(), NumberRange(min=0)])

    status = SelectField("Статус", choices=STATUS_CHOICES, validators=[DataRequired()])
    mileage_km = FloatField("Пробег, км", validators=[Optional(), NumberRange(min=0)])
    image_url = StringField("Ссылка на фото", validators=[Optional(), Length(max=500)])
    description = TextAreaField("Описание", validators=[Optional(), Length(max=2000)])

    base_lat = FloatField("Широта парковки", validators=[Optional()])
    base_lng = FloatField("Долгота парковки", validators=[Optional()])
    submit = SubmitField("Сохранить")


class CategoryForm(FlaskForm):
    name = StringField("Название", validators=[DataRequired(), Length(max=80)])
    description = StringField("Описание", validators=[Optional(), Length(max=255)])
    submit = SubmitField("Сохранить")


class BookingForm(FlaskForm):
    car_id = HiddenField()
    start_at = DateTimeLocalField("Начало аренды", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    end_at = DateTimeLocalField("Конец аренды", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    pickup_address = StringField("Адрес получения", validators=[Optional(), Length(max=255)])
    pickup_lat = HiddenField()
    pickup_lng = HiddenField()
    dropoff_address = StringField("Адрес возврата", validators=[Optional(), Length(max=255)])
    dropoff_lat = HiddenField()
    dropoff_lng = HiddenField()
    notes = TextAreaField("Комментарий", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Забронировать")

    def validate_end_at(self, field):
        if self.start_at.data and field.data and field.data <= self.start_at.data:
            raise ValidationError("Конец аренды должен быть позже начала.")
        if self.start_at.data and self.start_at.data < datetime.now().replace(second=0, microsecond=0):
            raise ValidationError("Дата начала не может быть в прошлом.")


EXPENSE_CATEGORIES = [
    ("fuel", "Топливо"),
    ("maintenance", "ТО"),
    ("repair", "Ремонт"),
    ("insurance", "Страховка"),
    ("tax", "Налог"),
    ("wash", "Мойка"),
    ("other", "Прочее"),
]


class ExpenseForm(FlaskForm):
    car_id = SelectField("Автомобиль", coerce=int, validators=[DataRequired()])
    category = SelectField("Категория", choices=EXPENSE_CATEGORIES, validators=[DataRequired()])
    amount = FloatField("Сумма, ₸", validators=[DataRequired(), NumberRange(min=0)])
    description = StringField("Описание", validators=[Optional(), Length(max=255)])
    incurred_on = DateField("Дата", validators=[DataRequired()])
    submit = SubmitField("Сохранить")


class ReviewForm(FlaskForm):
    rating = SelectField("Оценка", choices=[(str(i), "★" * i) for i in range(1, 6)], validators=[DataRequired()])
    comment = TextAreaField("Комментарий", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Опубликовать")


class UserAdminForm(FlaskForm):
    full_name = StringField("ФИО", validators=[DataRequired(), Length(2, 120)])
    email = EmailField("E-mail", validators=[DataRequired(), Email()])
    phone = StringField("Телефон", validators=[Optional(), Length(max=40)])
    license_number = StringField("Водительское", validators=[Optional(), Length(max=40)])
    role = SelectField("Роль", choices=[("client", "Клиент"), ("admin", "Администратор")])
    balance = FloatField("Баланс, ₸", validators=[Optional(), NumberRange(min=0)])
    is_active_flag = BooleanField("Активен", default=True)
    new_password = PasswordField("Новый пароль", validators=[Optional(), Length(6, 64)])
    submit = SubmitField("Сохранить")
