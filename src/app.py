from flask import Flask, render_template, request, flash, redirect, url_for
import pg8000
from dotenv import load_dotenv
import os

app = Flask(__name__)

load_dotenv()

db_url = os.getenv("URL")
db_usern = os.getenv("USERN")
db_pass = os.getenv("PASS")