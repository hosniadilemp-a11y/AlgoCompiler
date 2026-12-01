from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Message
from web.models import db, User
from sqlalchemy import func
from web.extensions import oauth, mail
import re
from urllib.parse import urlparse, urljoin

auth_bp = Blueprint('auth', __name__)


def is_safe_redirect_target(target):
    if not target:
        return False
    host_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))
    return redirect_url.scheme in ('http', 'https') and host_url.netloc == redirect_url.netloc

# Register OAuth clients
oauth.register(
    name='google',
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile'
    }
)

oauth.register(
    name='github',
    api_base_url='https://api.github.com/',
    access_token_url='https://github.com/login/oauth/access_token',
    authorize_url='https://github.com/login/oauth/authorize',
    client_kwargs={'scope': 'user:email'},
)

import random
from datetime import datetime, timedelta, timezone

def generate_verification_code():
    return f"{random.randint(100000, 999999)}"


def _is_user_locked_out(user):
    if not user or not user.lockout_until:
        return False
    lockout = user.lockout_until
    if lockout.tzinfo is None:
        lockout = lockout.replace(tzinfo=timezone.utc)
    return lockout > datetime.now(timezone.utc)


def normalize_security_answer(answer):
    return str(answer or '').strip().casefold()


def hash_security_answer(answer):
    return generate_password_hash(normalize_security_answer(answer))


def is_hashed_security_answer(value):
    text = str(value or '')
    return text.startswith('scrypt:') or text.startswith('pbkdf2:')


def verify_security_answer(user, submitted_answer):
    stored_answer = str(user.security_answer or '')
    candidate = normalize_security_answer(submitted_answer)

    if not stored_answer or not candidate:
        return False

    if is_hashed_security_answer(stored_answer):
        return check_password_hash(stored_answer, candidate)

    if candidate == normalize_security_answer(stored_answer):
        user.security_answer = hash_security_answer(candidate)
        return True

    return False


def migrate_security_answers_to_hashes():
    updated = 0
    users = User.query.filter(User.security_answer.isnot(None)).all()

    for user in users:
        stored_answer = str(user.security_answer or '').strip()
        if not stored_answer or is_hashed_security_answer(stored_answer):
            continue
        user.security_answer = hash_security_answer(stored_answer)
        updated += 1

    if updated:
        db.session.commit()

    return updated

def validate_password_strength(password):
    """
    Validates that the password:
    - Is at least 8 characters long
    - Contains at least one uppercase letter
    - Contains at least one lowercase letter
    - Contains at least one digit
    - Contains at least one special character
    """
    if len(password) < 8:
        return False, "Le mot de passe doit contenir au moins 8 caractères."
    if not re.search(r"[a-z]", password):
        return False, "Le mot de passe doit contenir au moins une lettre minuscule."
    if not re.search(r"[A-Z]", password):
        return False, "Le mot de passe doit contenir au moins une lettre majuscule."
    if not re.search(r"\d", password):
        return False, "Le mot de passe doit contenir au moins un chiffre."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Le mot de passe doit contenir au moins un caractère spécial."
    return True, ""

def generate_math_captcha():
    num1 = random.randint(1, 12)
    num2 = random.randint(1, 10)
    operator = random.choice(['+', '-', '*'])
    
    # Word representations for numbers 0-12 in French
    words = {
        0: "zéro", 1: "un", 2: "deux", 3: "trois", 3: "trois", 4: "quatre", 5: "cinq",
        6: "six", 7: "sept", 8: "huit", 9: "neuf", 10: "dix",
        11: "onze", 12: "douze"
    }
    
    if operator == '-' and num1 < num2:
        num1, num2 = num2, num1
        
    if operator == '*':
        # Keep multiplication simpler
        num1 = random.randint(2, 9)
        num2 = random.randint(2, 9)
        
    if operator == '+':
        answer = num1 + num2
        op_str = "plus"
    elif operator == '-':
        answer = num1 - num2
        op_str = "moins"
    else:
        answer = num1 * num2
        op_str = "fois"
    
    # Randomly use words for the numbers
    n1_str = words[num1] if random.random() > 0.4 else str(num1)
    n2_str = words[num2] if random.random() > 0.4 else str(num2)
    
    session['captcha_answer'] = str(answer)
    return f"Combien font {n1_str} {op_str} {n2_str} ?"

def send_email(to, subject, template):
    msg = Message(
        subject,
        recipients=[to],
        html=template,
        sender=current_app.config['MAIL_DEFAULT_SENDER']
    )
    try:
         mail.send(msg)
         return True
    except Exception as e:
         print(f"Failed to send email: {e}")
         return False

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password')
        
        user = User.query.filter(func.lower(User.email) == email.lower()).first()
        
        if not user:
            flash('Adresse e-mail ou mot de passe incorrect.', 'danger')
            return redirect(url_for('auth.login'))
            
        if _is_user_locked_out(user):
            flash('Votre compte est temporairement bloqué en raison de trop nombreuses tentatives. Réessayez plus tard.', 'danger')
            return redirect(url_for('auth.login'))
            
        if not user.password_hash or not check_password_hash(user.password_hash, password):
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            if user.failed_login_attempts >= 3:
                flash('Trop de tentatives échouées. Veuillez réinitialiser votre mot de passe.', 'warning')
            else:
                flash('Adresse e-mail ou mot de passe incorrect.', 'danger')
            db.session.commit()
            return redirect(url_for('auth.login'))
            
        # EMAIL VERIFICATION FROZEN: skip email_verified check
        # if not user.email_verified:
        #     session['verify_email'] = user.email
        #     flash('Veuillez vérifier votre adresse e-mail. Vous pouvez saisir le code envoyé ou en demander un nouveau.', 'warning')
        #     return redirect(url_for('auth.verify'))
            
        # Success login
        if user.failed_login_attempts and user.failed_login_attempts > 0:
            user.failed_login_attempts = 0
            db.session.commit()
            
        login_user(user, remember=True)
        next_page = request.args.get('next')
        if next_page and is_safe_redirect_target(next_page):
            return redirect(next_page)
        return redirect(url_for('index'))
        
    return render_template('auth/login.html')

# Expanded list of Computer Science pioneers and algorithmic concepts
CS_PIONEER_NAMES = [
    # Computer Science Pioneers & Theorists
    "Turing", "Lovelace", "AlKhwarizmi", "Dijkstra", "Knuth", "Shannon", "Boole",
    "VonNeumann", "Hopper", "Ritchie", "Torvalds", "Lamport", "Wirth", "Hamilton",
    "McCarthy", "Chomsky", "Karp", "Tarjan", "Babbage", "Pascal", "Fermat", "Euler",
    "Fourier", "Floyd", "Warshall", "Kruskal", "Prim", "Bellman", "Ford", "Huffman",
    "Rivest", "Shamir", "Adleman", "Diffie", "Hellman", "Backus", "Naur", "Stroustrup",
    "Gosling", "BernersLee", "Cerf", "Kahn", "LeCun", "Hinton", "Bengio", "Russell",
    "Norvig", "Kay", "Thompson", "Kernighan", "Codd", "Milner", "Pnueli",
    # Core Computing & Algorithm Concepts
    "QuickSort", "MergeSort", "BinaryTree", "RedBlack", "AVL", "Trie", "Recursion",
    "Stack", "Queue", "Heap", "Graph", "Matrix", "HashByte", "Pointer", "Bitwise",
    "Lexer", "Parser", "Compiler", "Lambda", "Token", "Syntax", "Kernel", "Daemon"
]

@auth_bp.route('/signup', methods=['GET', 'POST'])
@auth_bp.route('/register', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    from web.models import get_current_academic_year
    current_acad_year = get_current_academic_year()
    academic_year_display = f"{current_acad_year - 1}–{current_acad_year}"

    if request.method == 'POST':
        email = request.form.get('email')
        digit_code = (request.form.get('digit_code') or '').strip()
        cs_pioneer = (request.form.get('cs_pioneer') or '').strip()
        submitted_name = (request.form.get('name') or '').strip()
        security_question = request.form.get('security_question')
        security_answer = request.form.get('security_answer')
        date_of_birth_str = request.form.get('date_of_birth')
        password = request.form.get('password')
        captcha_input = request.form.get('captcha')
        
        # Verify Captcha
        if not captcha_input or captcha_input.strip() != session.get('captcha_answer'):
            flash('Réponse de sécurité (Captcha) incorrecte.', 'danger')
            return redirect(url_for('auth.signup'))
        
        # Validation
        is_strong, msg = validate_password_strength(password)
        if not is_strong:
            flash(msg, 'danger')
            return redirect(url_for('auth.signup'))
            
        # Check existing email (case-insensitive)
        user_by_email = User.query.filter(func.lower(User.email) == email.lower()).first()
        if user_by_email:
            if _is_user_locked_out(user_by_email):
                flash('Ce compte est temporairement bloqué. Réessayez plus tard.', 'danger')
                return redirect(url_for('auth.signup'))
            flash('Un compte avec cet e-mail existe déjà.', 'danger')
            return redirect(url_for('auth.signup'))
            
        # Format Pseudo according to Option C: <Name>#<4-digits>
        if digit_code and cs_pioneer:
            if not re.match(r'^\d{4}$', digit_code):
                flash('Le code à 4 chiffres doit comporter exactement 4 chiffres numériques (ex: 4821).', 'danger')
                return redirect(url_for('auth.signup'))
            name = f"{cs_pioneer}#{digit_code}"
        elif submitted_name and '#' in submitted_name:
            parts = submitted_name.split('#', 1)
            pioneer_part = parts[0].strip()
            digit_part = parts[1].strip()
            if len(digit_part) == 4 and digit_part.isdigit():
                name = f"{pioneer_part}#{digit_part}"
            else:
                flash('Le format du pseudo doit être Nom#4Chiffres (ex: Turing#4821).', 'danger')
                return redirect(url_for('auth.signup'))
        elif digit_code:
            if not re.match(r'^\d{4}$', digit_code):
                flash('Le code à 4 chiffres doit comporter exactement 4 chiffres numériques (ex: 4821).', 'danger')
                return redirect(url_for('auth.signup'))
            name = f"{random.choice(CS_PIONEER_NAMES)}#{digit_code}"
        elif submitted_name:
            name = submitted_name
        else:
            flash('Veuillez renseigner votre code à 4 chiffres pour générer votre pseudo.', 'danger')
            return redirect(url_for('auth.signup'))
            
        # Check existing name (case-insensitive)
        user_by_name = User.query.filter(func.lower(User.name) == name.strip().lower()).first()
        if user_by_name:
            flash(f'Le pseudo "{name}" est déjà attribué. Veuillez choisir un autre code à 4 chiffres ou un autre pionnier.', 'danger')
            return redirect(url_for('auth.signup'))
            
        # Parse date
        date_of_birth = None
        if date_of_birth_str:
            try:
                date_of_birth = datetime.strptime(date_of_birth_str, '%Y-%m-%d').date()
            except ValueError:
                pass
                
        # Academic study year determined automatically by calendar rule
        study_year = str(current_acad_year)

        # Create user
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(
            email=email, 
            name=name,
            security_question=security_question,
            security_answer=hash_security_answer(security_answer),
            date_of_birth=date_of_birth, 
            study_year=study_year, 
            password_hash=hashed_password
        )
        db.session.add(new_user)
        db.session.commit()
        
        # EMAIL VERIFICATION FROZEN: auto-verify account immediately
        new_user.email_verified = True
        db.session.commit()

        session.pop('captcha_answer', None)
        flash('Inscription réussie ! Vous pouvez maintenant vous connecter.', 'success')
        return redirect(url_for('auth.login'))
    
    captcha_text = generate_math_captcha()
    initial_cs_name = random.choice(CS_PIONEER_NAMES)
    return render_template(
        'auth/signup.html', 
        captcha_text=captcha_text,
        cs_names=CS_PIONEER_NAMES,
        initial_cs_name=initial_cs_name,
        academic_year=str(current_acad_year),
        academic_year_display=academic_year_display
    )

@auth_bp.route('/verify', methods=['GET', 'POST'])
def verify():
    email = session.get('verify_email')
    
    if request.method == 'POST':
        form_email = request.form.get('email') or email
        code = request.form.get('code')
        user = User.query.filter_by(email=form_email).first()
        
        if not user:
            flash('Utilisateur introuvable.', 'danger')
            return redirect(url_for('auth.login'))
            
        if user.email_verified:
            flash('Le compte a déjà été vérifié. Veuillez vous connecter.', 'success')
            return redirect(url_for('auth.login'))
            
        if user.verification_code == code:
            user.email_verified = True
            user.verification_code = None
            db.session.commit()
            flash('Votre compte a été vérifié avec succès. Vous pouvez maintenant vous connecter.', 'success')
            # Clear session
            session.pop('verify_email', None)
            return redirect(url_for('auth.login'))
        else:
            flash('Code de vérification incorrect.', 'danger')
            return render_template('auth/verify.html', email=form_email)
            
    if not email:
        return redirect(url_for('auth.login'))
        
    captcha_text = generate_math_captcha()
    return render_template('auth/verify.html', email=email, captcha_text=captcha_text)

@auth_bp.route('/resend_code', methods=['POST'])
def resend_code():
    email = session.get('verify_email') or request.form.get('email')
    captcha_input = request.form.get('captcha')
    
    # Check simple captcha if provided
    if not captcha_input or captcha_input.strip() != session.get('captcha_answer', ''):
        flash('Réponse de sécurité (Captcha) incorrecte.', 'danger')
        return redirect(url_for('auth.verify'))
        
    user = User.query.filter_by(email=email).first()
    
    if user and not user.email_verified:
        # Check lockout
        if user.lockout_until and user.lockout_until > datetime.now(timezone.utc):
            flash("Vous avez atteint la limite de renvoi. Veuillez revenir dans 6 heures.", "danger")
            return redirect(url_for('auth.verify'))
            
        user.resend_attempts = (user.resend_attempts or 0) + 1
        
        if user.resend_attempts > 2:
            # Lock out for 6 hours
            user.lockout_until = datetime.now(timezone.utc) + timedelta(hours=6)
            db.session.commit()
            flash("Nombre maximal de renvois atteint. Votre compte est bloqué pour 6 heures. Veuillez réessayer plus tard.", "danger")
            return redirect(url_for('auth.verify'))
            
        code = generate_verification_code()
        user.verification_code = code
        db.session.commit()
        
        html = render_template('auth/activate.html', code=code, name=user.name)
        subject = "Nouveau code de vérification AlgoCompiler"
        send_email(user.email, subject, html)
        print(f"\n--- DEBUG: RESEND EMAIL CODE FOR {user.email}: {code} ---\n")
        
        session.pop('captcha_answer', None)
        flash('Un nouveau code de vérification a été envoyé !', 'info')
    else:
        flash("Impossible d'envoyer un nouveau code. Compte introuvable ou déjà vérifié.", "danger")
        
    return redirect(url_for('auth.verify'))

@auth_bp.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        captcha_input = request.form.get('captcha')
        
        # Verify Captcha
        if not captcha_input or captcha_input.strip() != session.get('captcha_answer'):
            flash('Réponse de sécurité (Captcha) incorrecte.', 'danger')
            return redirect(url_for('auth.forgot_password'))
            
        user = User.query.filter(func.lower(User.email) == email.lower()).first()
        
        if user and user.password_hash:
            # Check if locked out
            if user.lockout_until and user.lockout_until > datetime.now(timezone.utc):
                flash('Ce compte est temporairement bloqué. Réessayez plus tard.', 'danger')
                return redirect(url_for('auth.forgot_password'))
                
            user.reset_code = 'PENDING'
            db.session.commit()
            
            session.pop('captcha_answer', None)
            flash('Votre demande a été envoyée à un administrateur. Vous recevrez très prochainement votre nouveau mot de passe par e-mail.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Aucun compte (avec mot de passe) n\'est associé à cet e-mail.', 'danger')
            
    captcha_text = generate_math_captcha()
    return render_template('auth/forgot_password.html', captcha_text=captcha_text)

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    session.pop('admin_logged_in', None)
    session.pop('admin_user_id', None)
    session.pop('admin_user_name', None)
    session.pop('admin_user_email', None)
    return redirect(url_for('index'))

@auth_bp.route('/login/<provider>')
def oauth_login(provider):
    if provider == 'google':
        redirect_uri = url_for('auth.oauth_auth', provider='google', _external=True)
        return oauth.google.authorize_redirect(redirect_uri)
    elif provider == 'github':
        redirect_uri = url_for('auth.oauth_auth', provider='github', _external=True)
        return oauth.github.authorize_redirect(redirect_uri)
    return redirect(url_for('auth.login'))

@auth_bp.route('/auth/<provider>')
def oauth_auth(provider):
    try:
        if provider == 'google':
             token = oauth.google.authorize_access_token()
             user_info = token.get('userinfo')
             
             if user_info:
                 email = user_info['email']
                 oauth_id = str(user_info['sub'])
             else:
                 flash("Erreur lors de la récupération des informations Google.", "danger")
                 return redirect(url_for('auth.login'))
                 
        elif provider == 'github':
             token = oauth.github.authorize_access_token()
             resp = oauth.github.get('user')
             user_info = resp.json()
             
             # GitHub might not return email directly if private
             email = user_info.get('email')
             if not email:
                 # Fetch emails manually
                 resp_emails = oauth.github.get('user/emails')
                 emails = resp_emails.json()
                 for e in emails:
                     if e.get('primary') and e.get('verified'):
                         email = e['email']
                         break
             
             oauth_id = str(user_info['id'])
             
        else:
             return redirect(url_for('auth.login'))
             
        if not email:
            flash("Impossible de récupérer l'adresse e-mail depuis le fournisseur.", "danger")
            return redirect(url_for('auth.login'))
            
        # Find user or create
        user = User.query.filter_by(email=email).first()
        if user:
             # Check lockout
             if _is_user_locked_out(user):
                 flash('Votre compte est temporairement bloqué. Réessayez plus tard.', 'danger')
                 return redirect(url_for('auth.login'))
                 
             # Update oauth info if missing
             if not user.oauth_provider:
                 user.oauth_provider = provider
                 user.oauth_id = oauth_id
                 user.email_verified = True
                 db.session.commit()
        else:
             # Create new user with Option C format: <Pioneer>#<4-digits>
             pioneer = random.choice(CS_PIONEER_NAMES)
             digits = f"{random.randint(1000, 9999)}"
             unique_name = f"{pioneer}#{digits}"
             counter = 0
             
             while User.query.filter(func.lower(User.name) == unique_name.lower()).first():
                 counter += 1
                 pioneer = random.choice(CS_PIONEER_NAMES)
                 digits = f"{random.randint(1000, 9999)}"
                 unique_name = f"{pioneer}#{digits}"
                 if counter > 50:
                     unique_name = f"{pioneer}#{random.randint(10000, 99999)}"
                     break
                     
             from web.models import get_current_academic_year
             study_year = str(get_current_academic_year())
             user = User(
                 email=email, 
                 name=unique_name, 
                 study_year=study_year,
                 oauth_provider=provider, 
                 oauth_id=oauth_id, 
                 email_verified=True
             )
             db.session.add(user)
             db.session.commit()
                 
        login_user(user, remember=True)
        return redirect(url_for('index'))
         
    except Exception as e:
        print(f"OAuth Error: {e}")
        flash('Échec de la connexion. Veuillez réessayer.', 'danger')
        return redirect(url_for('auth.login'))

@auth_bp.route('/complete_profile', methods=['POST'])
@login_required
def complete_profile():
    if request.args.get('dismiss'):
        session['profile_modal_dismissed'] = True
        return jsonify({'success': True})
        
    data = request.get_json(silent=True) or request.form
    password = data.get('password')
    security_question = data.get('security_question')
    security_answer = data.get('security_answer')
    
    if not password or not security_question or not security_answer:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'Tous les champs sont obligatoires.'}), 400
        flash('Tous les champs sont obligatoires.', 'danger')
        return redirect(url_for('index'))
        
    is_strong, msg = validate_password_strength(password)
    if not is_strong:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': msg}), 400
        flash(msg, 'danger')
        return redirect(url_for('index'))
        
    current_user.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    current_user.security_question = security_question
    current_user.security_answer = hash_security_answer(security_answer)
    current_user.force_password_change = False
    db.session.commit()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'success': True, 'message': 'Profil complété avec succès !'})
    flash('Profil complété avec succès !', 'success')
    return redirect(url_for('index'))
