#!/usr/bin/env python3
"""
COX'S BAZAR SURF HUB — ALL-IN-ONE APPLICATION
==============================================
One-stop solution: serves public website (index.html), admin panel (admin.html),
and REST API. Admin login unlocks full CRUD and API key management.

Run: python app.py
Then open: http://localhost:5000
Admin:    http://localhost:5000/admin   (admin@surfhub.com / admin123)
"""

import os
import hashlib
import json
from datetime import datetime
from functools import wraps

from flask import Flask, request, jsonify, session, send_file
from flask_cors import CORS

# Optional AI imports – app works without them (fallback to built-in logic)
try:
    from google import genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False


app = Flask(__name__)
app.secret_key = os.urandom(24).hex()
CORS(app, supports_credentials=True)

# ----------------------------------------------------------------------
# In‑memory database (reset on each run — perfect for demo/development)
# ----------------------------------------------------------------------
DB = {
    "users": {},
    "bookings": [],
    "orders": [],
    "newsletter": set(),
    "ai_plans": {},
    "instructors": [
        {"id": 1, "name": "Rashed", "exp": "12 years", "lang": "EN/BN", "rating": 4.9,
         "reviews": 340, "bio": "ISA certified, former national team member.",
         "img": "https://randomuser.me/api/portraits/men/32.jpg"},
        {"id": 2, "name": "Maya", "exp": "8 years", "lang": "EN/FR", "rating": 4.8,
         "reviews": 210, "bio": "Specialized in women's surf coaching.",
         "img": "https://randomuser.me/api/portraits/women/44.jpg"},
        {"id": 3, "name": "Tom", "exp": "15 years", "lang": "EN/ES", "rating": 5.0,
         "reviews": 520, "bio": "Australian pro surfer, competition coach.",
         "img": "https://randomuser.me/api/portraits/men/75.jpg"},
    ],
    "lessons": [
        {"id": 1, "name": "Beginner Lesson", "level": 1, "duration": "3 hours", "price": 45,
         "description": "Safety, paddling, pop-up, white water riding."},
        {"id": 2, "name": "Intermediate Coaching", "level": 2, "duration": "3 hours", "price": 55,
         "description": "Green wave riding, turning technique."},
        {"id": 3, "name": "Private Coaching", "level": 0, "duration": "2 hours", "price": 90,
         "description": "1-on-1 with video analysis, all levels."},
        {"id": 4, "name": "Kids Surf Lesson", "level": 1, "duration": "2 hours", "price": 40,
         "description": "Fun & safe introduction for ages 6-12."},
    ],
    "products": [
        {"id": 1, "name": "Soft-Top Board", "price": 299, "category": "boards",
         "description": "8ft foam, ideal for beginners"},
        {"id": 2, "name": "Wetsuit 3/2mm", "price": 159, "category": "wetsuits",
         "description": "Full-body, flexible neoprene"},
        {"id": 3, "name": "Reef-Safe Sunscreen", "price": 24, "category": "accessories",
         "description": "SPF 50+, ocean-friendly"},
        {"id": 4, "name": "Surf Hub Cap", "price": 29, "category": "merch",
         "description": "Embroidered, one-size"},
    ],
    "memberships": [
        {"id": 1, "name": "Wave Rider", "price": 29, "period": "month",
         "features": ["2 lessons/month", "Community access", "10% shop discount"]},
        {"id": 2, "name": "Ocean Pro", "price": 79, "period": "month",
         "features": ["Unlimited lessons", "AI Coach", "20% shop discount", "Priority booking"]},
        {"id": 3, "name": "Surf Legend", "price": 199, "period": "month",
         "features": ["Everything in Pro", "Private coaching 2x/month",
                      "Free camp access", "30% shop discount"]},
    ],
    "testimonials": [
        {"id": 1, "name": "Alex Thompson", "country": "London, UK",
         "quote": "Highlight of my Asia trip. I stood up on day one!",
         "stars": 5, "img": "https://randomuser.me/api/portraits/men/45.jpg"},
        {"id": 2, "name": "María García", "country": "Barcelona, Spain",
         "quote": "Maya helped me catch green waves in one week!",
         "stars": 5, "img": "https://randomuser.me/api/portraits/women/68.jpg"},
        {"id": 3, "name": "Raj Patel", "country": "Mumbai, India",
         "quote": "The AI Coach improved my paddling dramatically.",
         "stars": 5, "img": "https://randomuser.me/api/portraits/men/23.jpg"},
    ],
    "gallery": [
        {"id": 1, "src": "https://images.pexels.com/photos/3280908/pexels-photo-3280908.jpeg?auto=compress&cs=tinysrgb&w=400",
         "category": "lessons"},
        {"id": 2, "src": "https://images.pexels.com/photos/3900517/pexels-photo-3900517.jpeg?auto=compress&cs=tinysrgb&w=400",
         "category": "events"},
        {"id": 3, "src": "https://images.pexels.com/photos/3280909/pexels-photo-3280909.jpeg?auto=compress&cs=tinysrgb&w=400",
         "category": "lessons"},
        {"id": 4, "src": "https://images.pexels.com/photos/2099603/pexels-photo-2099603.jpeg?auto=compress&cs=tinysrgb&w=400",
         "category": "lifestyle"},
        {"id": 5, "src": "https://images.pexels.com/photos/416676/pexels-photo-416676.jpeg?auto=compress&cs=tinysrgb&w=400",
         "category": "lifestyle"},
        {"id": 6, "src": "https://images.pexels.com/photos/863977/pexels-photo-863977.jpeg?auto=compress&cs=tinysrgb&w=400",
         "category": "lessons"},
    ],
    "blog": [
        {"id": 1, "title": "Beginner's Surf Guide", "tag": "Guide",
         "excerpt": "5 essential tips for your first time.",
         "img": "https://images.pexels.com/photos/3280908/pexels-photo-3280908.jpeg?auto=compress&cs=tinysrgb&w=400"},
        {"id": 2, "title": "Best Spots in Bangladesh", "tag": "Travel",
         "excerpt": "Inani, Himchari — hidden breaks.",
         "img": "https://images.pexels.com/photos/3900517/pexels-photo-3900517.jpeg?auto=compress&cs=tinysrgb&w=400"},
        {"id": 3, "title": "Surf Fitness at Home", "tag": "Fitness",
         "excerpt": "10 exercises — no gym needed.",
         "img": "https://images.pexels.com/photos/863977/pexels-photo-863977.jpeg?auto=compress&cs=tinysrgb&w=400"},
    ],
    "camp": [
        {"id": 1, "day": "DAY 01", "title": "Welcome & Beach Tour",
         "img": "https://images.pexels.com/photos/416676/pexels-photo-416676.jpeg?auto=compress&cs=tinysrgb&w=600"},
        {"id": 2, "day": "DAY 02-04", "title": "Surf Training",
         "img": "https://images.pexels.com/photos/863977/pexels-photo-863977.jpeg?auto=compress&cs=tinysrgb&w=600"},
        {"id": 3, "day": "DAY 05", "title": "Sunset Session & BBQ",
         "img": "https://images.pexels.com/photos/1484774/pexels-photo-1484774.jpeg?auto=compress&cs=tinysrgb&w=600"},
        {"id": 4, "day": "DAY 06-07", "title": "Graduation",
         "img": "https://images.pexels.com/photos/2099603/pexels-photo-2099603.jpeg?auto=compress&cs=tinysrgb&w=600"},
    ],
    "site_settings": {
        "hero_title": "Ride the <span>Longest Wave</span>",
        "hero_subtitle": "World-class surf lessons, immersive camps, and AI-powered coaching on the world's longest natural sea beach.",
        "hero_badge": "Cox's Bazar, Bangladesh",
        "camp_price": "$399/week",
        "footer_tagline": "Cox's Bazar Surf Hub — Bangladesh's premier surf school.",
        "stats": [
            {"value": 5000, "label": "Surf Students"},
            {"value": 20, "label": "Instructors"},
            {"value": 15, "label": "Countries"},
            {"value": 98, "label": "Satisfaction %"},
        ],
    },
    "api_keys": {
        "gemini": os.environ.get('GEMINI_API_KEY', ''),
        "anthropic": os.environ.get('ANTHROPIC_API_KEY', ''),
    },
}

# Seed default admin user
DB['users']['admin@surfhub.com'] = {
    "name": "Admin",
    "email": "admin@surfhub.com",
    "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
    "role": "admin",
    "created_at": datetime.now().isoformat()
}


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


def is_admin():
    email = session.get('user')
    if not email or email not in DB['users']:
        return False
    return DB['users'][email].get('role') == 'admin'


def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not is_admin():
            return jsonify({"error": "Admin access required"}), 403
        return f(*args, **kwargs)
    return decorated


def next_id(collection):
    if not DB[collection]:
        return 1
    return max(item['id'] for item in DB[collection]) + 1


# ----------------------------------------------------------------------
# Public API endpoints (prefix /api/v1)
# ----------------------------------------------------------------------
@app.route('/api/v1/auth/register', methods=['POST'])
def register():
    data = request.json
    email = data.get('email', '').strip().lower()
    name = data.get('name', '').strip()
    password = data.get('password', '')
    if not email or not name or not password:
        return jsonify({"error": "All fields required"}), 400
    if email in DB['users']:
        return jsonify({"error": "Email already registered"}), 409

    DB['users'][email] = {
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "role": "user",
        "created_at": datetime.now().isoformat()
    }
    session['user'] = email
    return jsonify({"message": "Registered successfully",
                    "user": {"name": name, "email": email}}), 201


@app.route('/api/v1/auth/login', methods=['POST'])
def login():
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    user = DB['users'].get(email)
    if not user or user['password_hash'] != hash_password(password):
        return jsonify({"error": "Invalid credentials"}), 401
    session['user'] = email
    return jsonify({"message": "Login successful",
                    "user": {"name": user['name'], "email": email,
                             "role": user.get('role', 'user')}})


@app.route('/api/v1/auth/logout', methods=['POST'])
def logout():
    session.pop('user', None)
    return jsonify({"message": "Logged out"})


@app.route('/api/v1/auth/me', methods=['GET'])
def me():
    email = session.get('user')
    if not email or email not in DB['users']:
        return jsonify({"error": "Not authenticated"}), 401
    user = DB['users'][email]
    return jsonify({"name": user['name'], "email": user['email'],
                    "role": user.get('role', 'user')})


@app.route('/api/v1/instructors', methods=['GET'])
def get_instructors():
    return jsonify(DB['instructors'])


@app.route('/api/v1/lessons', methods=['GET'])
def get_lessons():
    return jsonify(DB['lessons'])


@app.route('/api/v1/bookings', methods=['POST'])
def create_booking():
    data = request.json
    booking = {
        "id": len(DB['bookings']) + 1,
        "user_name": data.get('name', 'Guest'),
        "user_email": data.get('email', ''),
        "lesson": data.get('lesson', ''),
        "instructor": data.get('instructor', ''),
        "date": data.get('date', ''),
        "time": data.get('time', ''),
        "payment_method": data.get('payment_method', 'stripe'),
        "status": "confirmed",
        "created_at": datetime.now().isoformat()
    }
    DB['bookings'].append(booking)
    return jsonify({"message": "Booking confirmed!", "booking": booking}), 201


@app.route('/api/v1/bookings', methods=['GET'])
def get_bookings():
    return jsonify(DB['bookings'])


@app.route('/api/v1/products', methods=['GET'])
def get_products():
    category = request.args.get('category')
    if category:
        return jsonify([p for p in DB['products'] if p['category'] == category])
    return jsonify(DB['products'])


@app.route('/api/v1/orders', methods=['POST'])
def create_order():
    data = request.json
    order = {
        "id": len(DB['orders']) + 1,
        "user_email": data.get('email', session.get('user', 'guest')),
        "items": data.get('items', []),
        "total": data.get('total', 0),
        "payment_method": data.get('payment_method', 'stripe'),
        "status": "processing",
        "created_at": datetime.now().isoformat()
    }
    DB['orders'].append(order)
    return jsonify({"message": "Order placed!", "order": order}), 201


@app.route('/api/v1/orders', methods=['GET'])
def get_orders():
    return jsonify(DB['orders'])


@app.route('/api/v1/memberships', methods=['GET'])
def get_memberships():
    return jsonify(DB['memberships'])


@app.route('/api/v1/newsletter', methods=['POST'])
def subscribe_newsletter():
    data = request.json
    email = data.get('email', '').strip().lower()
    if not email or '@' not in email:
        return jsonify({"error": "Invalid email"}), 400
    DB['newsletter'].add(email)
    return jsonify({"message": f"Subscribed! ({len(DB['newsletter'])} subscribers)"})


@app.route('/api/v1/testimonials', methods=['GET'])
def get_testimonials():
    return jsonify(DB['testimonials'])


@app.route('/api/v1/gallery', methods=['GET'])
def get_gallery():
    return jsonify(DB['gallery'])


@app.route('/api/v1/blog', methods=['GET'])
def get_blog():
    return jsonify(DB['blog'])


@app.route('/api/v1/camp', methods=['GET'])
def get_camp():
    return jsonify(DB['camp'])


@app.route('/api/v1/site-settings', methods=['GET'])
def get_site_settings():
    return jsonify(DB['site_settings'])


@app.route('/api/v1/analytics/summary', methods=['GET'])
def analytics():
    return jsonify({
        "total_users": len([u for u in DB['users'].values() if u.get('role') != 'admin']),
        "total_bookings": len(DB['bookings']),
        "total_orders": len(DB['orders']),
        "newsletter_subscribers": len(DB['newsletter']),
        "revenue_bookings": sum(55 for _ in DB['bookings']),
        "revenue_orders": sum(o.get('total', 0) for o in DB['orders']),
    })


# ----------------------------------------------------------------------
# Admin API (prefix /api/v1/admin)
# ----------------------------------------------------------------------
@app.route('/api/v1/admin/login', methods=['POST'])
def admin_login():
    data = request.json
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    user = DB['users'].get(email)
    if not user or user['password_hash'] != hash_password(password):
        return jsonify({"error": "Invalid credentials"}), 401
    if user.get('role') != 'admin':
        return jsonify({"error": "Not an admin account"}), 403
    session['user'] = email
    return jsonify({"message": "Admin login successful",
                    "user": {"name": user['name'], "email": email, "role": "admin"}})


@app.route('/api/v1/admin/check', methods=['GET'])
def admin_check():
    if is_admin():
        email = session.get('user')
        user = DB['users'][email]
        return jsonify({"authenticated": True,
                        "user": {"name": user['name'], "email": email, "role": "admin"}})
    return jsonify({"authenticated": False}), 401


@app.route('/api/v1/admin/dashboard', methods=['GET'])
@require_admin
def admin_dashboard():
    return jsonify({
        "total_users": len([u for u in DB['users'].values() if u.get('role') != 'admin']),
        "total_admins": len([u for u in DB['users'].values() if u.get('role') == 'admin']),
        "total_bookings": len(DB['bookings']),
        "total_orders": len(DB['orders']),
        "newsletter_subscribers": len(DB['newsletter']),
        "total_products": len(DB['products']),
        "total_lessons": len(DB['lessons']),
        "total_instructors": len(DB['instructors']),
        "total_testimonials": len(DB['testimonials']),
        "total_gallery": len(DB['gallery']),
        "total_blog": len(DB['blog']),
        "total_memberships": len(DB['memberships']),
        "revenue_bookings": sum(55 for _ in DB['bookings']),
        "revenue_orders": sum(o.get('total', 0) for o in DB['orders']),
        "gemini_key_set": bool(DB['api_keys'].get('gemini')),
        "anthropic_key_set": bool(DB['api_keys'].get('anthropic')),
    })


@app.route('/api/v1/admin/users', methods=['GET'])
@require_admin
def admin_get_users():
    return jsonify([{"email": e, "name": u['name'], "role": u.get('role', 'user'),
                     "created_at": u['created_at']} for e, u in DB['users'].items()])


@app.route('/api/v1/admin/users', methods=['POST'])
@require_admin
def admin_create_user():
    data = request.json
    email = data.get('email', '').strip().lower()
    if not email or email in DB['users']:
        return jsonify({"error": "Invalid or duplicate email"}), 400
    DB['users'][email] = {
        "name": data.get('name', ''),
        "email": email,
        "password_hash": hash_password(data.get('password', 'changeme')),
        "role": data.get('role', 'user'),
        "created_at": datetime.now().isoformat()
    }
    return jsonify({"message": "User created"}), 201


@app.route('/api/v1/admin/users/<path:email>', methods=['PUT'])
@require_admin
def admin_update_user(email):
    email = email.lower()
    if email not in DB['users']:
        return jsonify({"error": "User not found"}), 404
    data = request.json
    if 'name' in data:
        DB['users'][email]['name'] = data['name']
    if 'role' in data:
        DB['users'][email]['role'] = data['role']
    if 'password' in data and data['password']:
        DB['users'][email]['password_hash'] = hash_password(data['password'])
    return jsonify({"message": "User updated"})


@app.route('/api/v1/admin/users/<path:email>', methods=['DELETE'])
@require_admin
def admin_delete_user(email):
    email = email.lower()
    if email == session.get('user'):
        return jsonify({"error": "Cannot delete yourself"}), 400
    if email in DB['users']:
        del DB['users'][email]
        return jsonify({"message": "User deleted"})
    return jsonify({"error": "User not found"}), 404


# ----------------------------------------------------------------------
# API Keys (admin only)
# ----------------------------------------------------------------------
@app.route('/api/v1/admin/api-keys', methods=['GET'])
@require_admin
def get_api_keys():
    keys = DB['api_keys']
    masked = {}
    for k, v in keys.items():
        if v:
            masked[k] = v[:8] + '...' + v[-4:] if len(v) > 12 else '***'
        else:
            masked[k] = ''
    return jsonify({"keys": masked, "gemini_available": GEMINI_AVAILABLE,
                    "anthropic_available": ANTHROPIC_AVAILABLE})


@app.route('/api/v1/admin/api-keys', methods=['PUT'])
@require_admin
def update_api_keys():
    data = request.json
    if 'gemini' in data and data['gemini']:
        DB['api_keys']['gemini'] = data['gemini']
        os.environ['GEMINI_API_KEY'] = data['gemini']
    if 'anthropic' in data and data['anthropic']:
        DB['api_keys']['anthropic'] = data['anthropic']
        os.environ['ANTHROPIC_API_KEY'] = data['anthropic']
    return jsonify({"message": "API keys updated"})


@app.route('/api/v1/admin/api-keys/<key_name>', methods=['DELETE'])
@require_admin
def delete_api_key(key_name):
    if key_name in DB['api_keys']:
        DB['api_keys'][key_name] = ''
        env_map = {'gemini': 'GEMINI_API_KEY', 'anthropic': 'ANTHROPIC_API_KEY'}
        if key_name in env_map and env_map[key_name] in os.environ:
            del os.environ[env_map[key_name]]
        return jsonify({"message": f"{key_name} key removed"})
    return jsonify({"error": "Unknown key"}), 404


# ----------------------------------------------------------------------
# CRUD factories for list‑based collections
# ----------------------------------------------------------------------
def make_crud(collection, fields, name_singular):
    def create_item():
        data = request.json
        item = {"id": next_id(collection)}
        for f in fields:
            item[f] = data.get(f, [] if f == 'features' else '')
        DB[collection].append(item)
        return jsonify({"message": f"{name_singular} created",
                        name_singular.lower(): item}), 201

    def update_item(id):
        item = next((x for x in DB[collection] if x['id'] == id), None)
        if not item:
            return jsonify({"error": f"{name_singular} not found"}), 404
        data = request.json
        for f in fields:
            if f in data:
                item[f] = data[f]
        return jsonify({"message": f"{name_singular} updated",
                        name_singular.lower(): item})

    def delete_item(id):
        DB[collection] = [x for x in DB[collection] if x['id'] != id]
        return jsonify({"message": f"{name_singular} deleted"})

    return create_item, update_item, delete_item


# Register admin CRUD endpoints
crud_endpoints = [
    ('lessons', ['name', 'level', 'duration', 'price', 'description'], 'Lesson'),
    ('instructors', ['name', 'exp', 'lang', 'rating', 'reviews', 'bio', 'img'], 'Instructor'),
    ('products', ['name', 'price', 'category', 'description'], 'Product'),
    ('memberships', ['name', 'price', 'period', 'features'], 'Membership'),
    ('testimonials', ['name', 'country', 'quote', 'stars', 'img'], 'Testimonial'),
    ('gallery', ['src', 'category'], 'Image'),
    ('blog', ['title', 'tag', 'excerpt', 'img'], 'Post'),
    ('camp', ['day', 'title', 'img'], 'Camp'),
]

for col, fields, singular in crud_endpoints:
    create, update, delete = make_crud(col, fields, singular)
    app.add_url_rule(f'/api/v1/admin/{col}', f'admin_create_{col}',
                     require_admin(create), methods=['POST'])
    app.add_url_rule(f'/api/v1/admin/{col}/<int:id>', f'admin_update_{col}',
                     require_admin(update), methods=['PUT'])
    app.add_url_rule(f'/api/v1/admin/{col}/<int:id>', f'admin_delete_{col}',
                     require_admin(delete), methods=['DELETE'])


# ----------------------------------------------------------------------
# Booking & Order admin endpoints (not covered by generic CRUD)
# ----------------------------------------------------------------------
@app.route('/api/v1/admin/bookings/<int:id>', methods=['PUT'])
@require_admin
def admin_update_booking(id):
    booking = next((b for b in DB['bookings'] if b['id'] == id), None)
    if not booking:
        return jsonify({"error": "Booking not found"}), 404
    data = request.json
    for key in ['status', 'lesson', 'instructor', 'date', 'time', 'user_name', 'user_email']:
        if key in data:
            booking[key] = data[key]
    return jsonify({"message": "Booking updated", "booking": booking})


@app.route('/api/v1/admin/bookings/<int:id>', methods=['DELETE'])
@require_admin
def admin_delete_booking(id):
    DB['bookings'] = [b for b in DB['bookings'] if b['id'] != id]
    return jsonify({"message": "Booking deleted"})


@app.route('/api/v1/admin/orders/<int:id>', methods=['PUT'])
@require_admin
def admin_update_order(id):
    order = next((o for o in DB['orders'] if o['id'] == id), None)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    data = request.json
    if 'status' in data:
        order['status'] = data['status']
    if 'total' in data:
        order['total'] = data['total']
    return jsonify({"message": "Order updated", "order": order})


@app.route('/api/v1/admin/orders/<int:id>', methods=['DELETE'])
@require_admin
def admin_delete_order(id):
    DB['orders'] = [o for o in DB['orders'] if o['id'] != id]
    return jsonify({"message": "Order deleted"})


@app.route('/api/v1/admin/newsletter', methods=['GET'])
@require_admin
def admin_get_newsletter():
    return jsonify(list(DB['newsletter']))


@app.route('/api/v1/admin/newsletter/<path:email>', methods=['DELETE'])
@require_admin
def admin_delete_newsletter(email):
    DB['newsletter'].discard(email.lower())
    return jsonify({"message": "Subscriber removed"})


@app.route('/api/v1/admin/site-settings', methods=['GET'])
@require_admin
def admin_get_site_settings():
    return jsonify(DB['site_settings'])


@app.route('/api/v1/admin/site-settings', methods=['PUT'])
@require_admin
def admin_update_site_settings():
    data = request.json
    for key in data:
        DB['site_settings'][key] = data[key]
    return jsonify({"message": "Site settings updated", "settings": DB['site_settings']})


# ----------------------------------------------------------------------
# AI Coach (with fallback: Gemini → Claude → built‑in)
# ----------------------------------------------------------------------
AI_PROMPT_TEMPLATE = """You are an expert surf coach, nutritionist, and fitness trainer.
Generate a personalized, comprehensive training plan for a surfer with these details:

- Age: {age}
- Height: {height}cm
- Weight: {weight}kg
- BMI: {bmi} ({bmi_category})
- TDEE: {tdee} kcal/day
- Surf Skill Level: {skill}
- Fitness Level: {fitness}
- Goal: {goal}

Provide the plan in this EXACT format with these sections:

📊 BODY ANALYSIS
(BMI, TDEE, calorie target, brief assessment)

🥗 DIET PLAN
(Full daily meal plan with 5 meals - breakfast, mid-morning, lunch, snack, dinner. Include specific foods and approximate calories per meal.)

💪 EXERCISE PLAN
(7-day weekly plan, day by day. Include specific exercises, sets, reps, and duration. Mix surf-specific training with general fitness.)

🏄 SURF PROGRESSION
(8-week progression plan specific to their skill level. Week by week milestones.)

💧 RECOVERY & WELLNESS
(Hydration, sleep, stretching recommendations)

Be specific, practical, and motivating. Use emoji sparingly for readability. Keep it structured and actionable."""


@app.route('/api/v1/ai/generate-plan', methods=['POST'])
def ai_generate_plan():
    data = request.json
    age = int(data.get('age', 25))
    height = float(data.get('height', 170))
    weight = float(data.get('weight', 70))
    skill = data.get('skill', 'Beginner')
    fitness = data.get('fitness', 'Medium')
    goal = data.get('goal', 'General fitness')

    height_m = height / 100
    bmi = round(weight / (height_m ** 2), 1)
    if bmi < 18.5:
        bmi_category = "Underweight"
    elif bmi < 25:
        bmi_category = "Normal"
    elif bmi < 30:
        bmi_category = "Overweight"
    else:
        bmi_category = "Obese"

    bmr = 10 * weight + 6.25 * height - 5 * age + 5
    activity_mult = {"Low": 1.3, "Medium": 1.55, "High": 1.75}.get(fitness, 1.55)
    tdee = round(bmr * activity_mult)

    prompt = AI_PROMPT_TEMPLATE.format(
        age=age, height=height, weight=weight, bmi=bmi,
        bmi_category=bmi_category, tdee=tdee, skill=skill,
        fitness=fitness, goal=goal
    )

    # Tier 1: Gemini
    gemini_key = DB['api_keys'].get('gemini') or os.environ.get('GEMINI_API_KEY', '')
    if GEMINI_AVAILABLE and gemini_key:
        try:
            client = genai.Client(api_key=gemini_key)
            response = client.models.generate_content(
                model="gemini-2.0-flash",
                contents=prompt
            )
            result = {
                "bmi": bmi,
                "bmi_category": bmi_category,
                "tdee": tdee,
                "plan": response.text,
                "source": "gemini-ai",
                "model": "gemini-2.0-flash",
                "generated_at": datetime.now().isoformat()
            }
            DB['ai_plans'][session.get('user', 'anonymous')] = result
            return jsonify(result)
        except Exception as e:
            print(f"Gemini API error: {e}")

    # Tier 2: Claude
    anthropic_key = DB['api_keys'].get('anthropic') or os.environ.get('ANTHROPIC_API_KEY', '')
    if ANTHROPIC_AVAILABLE and anthropic_key:
        try:
            client = anthropic.Anthropic(api_key=anthropic_key)
            message = client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                messages=[{"role": "user", "content": prompt}]
            )
            result = {
                "bmi": bmi,
                "bmi_category": bmi_category,
                "tdee": tdee,
                "plan": message.content[0].text,
                "source": "claude-ai",
                "model": "claude-3-sonnet",
                "generated_at": datetime.now().isoformat()
            }
            DB['ai_plans'][session.get('user', 'anonymous')] = result
            return jsonify(result)
        except Exception as e:
            print(f"Claude API error: {e}")

    # Tier 3: Built‑in (fallback)
    plan = generate_builtin_plan(age, height, weight, bmi, bmi_category, tdee, skill, fitness, goal)
    result = {
        "bmi": bmi,
        "bmi_category": bmi_category,
        "tdee": tdee,
        "plan": plan,
        "source": "built-in",
        "model": "rule-based",
        "generated_at": datetime.now().isoformat()
    }
    DB['ai_plans'][session.get('user', 'anonymous')] = result
    return jsonify(result)


def generate_builtin_plan(age, height, weight, bmi, bmi_category, tdee, skill, fitness, goal):
    if 'Lose' in goal or 'lose' in goal:
        cal_target = round(tdee * 0.85)
        cal_note = "Moderate deficit for fat loss"
    elif 'strength' in goal.lower() or 'paddle' in goal.lower():
        cal_target = round(tdee * 1.1)
        cal_note = "Slight surplus for muscle growth"
    elif 'Competition' in goal:
        cal_target = round(tdee * 1.05)
        cal_note = "Performance-focused nutrition"
    else:
        cal_target = tdee
        cal_note = "Maintenance calories"

    protein_g = round(weight * 1.6)

    plan = f"""━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   AI SURF COACH — TRAINING PLAN
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 BODY ANALYSIS
BMI: {bmi} ({bmi_category})
BMR: {round(10*weight+6.25*height-5*age+5)} kcal | TDEE: {tdee} kcal
Target: {cal_target} kcal/day — {cal_note}
Protein: {protein_g}g/day | Water: {round(weight*0.04,1)}L/day

🥗 DIET PLAN ({cal_target} kcal)
"""

    if bmi_category == 'Underweight':
        plan += """☀️ Breakfast (500): Oats+banana+PB+3 eggs
🕐 Snack (300): Protein shake+almonds
🍽️ Lunch (600): Rice+chicken+dal+salad
🕓 Snack (250): Dates+yogurt+granola
🌙 Dinner (550): Fish curry+sweet potato+veg
"""
    elif bmi_category == 'Normal':
        plan += """☀️ Breakfast (400): Smoothie bowl+granola
🕐 Snack (200): Boiled eggs+apple
🍽️ Lunch (500): Fish+brown rice+salad
🕓 Snack (200): Trail mix+coconut water
🌙 Dinner (450): Chicken+quinoa+greens
"""
    else:
        plan += """☀️ Breakfast (350): Egg whites+spinach+toast
🕐 Snack (150): Apple+10 almonds
🍽️ Lunch (400): Chicken salad+chickpeas
🕓 Snack (100): Cucumber+hummus
🌙 Dinner (350): Baked fish+broccoli+rice
"""

    plan += f"\nDaily: {protein_g}g protein | {round(weight*0.04,1)}L water\n\n💪 EXERCISE ({fitness} | {goal})\n"

    if 'Lose' in goal:
        plan += """Mon: 30min jog+core
Tue: Surf 2h+stretch
Wed: HIIT 20min+paddle
Thu: Surf 2h+yoga
Fri: Swim+strength
Sat: Free surf
Sun: Walk+stretch
"""
    elif 'strength' in goal.lower():
        plan += """Mon: Push-ups 4x15+pull-ups
Tue: Surf 2h+drills
Wed: Core+squats+lunges
Thu: Surf 2h+video
Fri: Swim+deadlifts
Sat: Free surf
Sun: Recovery
"""
    elif 'Competition' in goal:
        plan += """Mon: Sprints+agility
Tue: Surf 3h+video
Wed: Plyo+balance
Thu: Surf 3h+heats
Fri: Power+swim
Sat: Comp sim
Sun: Recovery
"""
    else:
        plan += """Mon: Jog+bodyweight
Tue: Surf 1.5h
Wed: Swim+yoga
Thu: Surf 1.5h
Fri: Stretch+cardio
Sat: Free surf
Sun: Rest
"""

    plan += f"\n🏄 SURF PROGRESSION ({skill})\n"

    if skill == 'Beginner':
        plan += """Wk1-2: Safety+paddling+white water
Wk3-4: Pop-up+balance+stance
Wk5-6: Green waves+etiquette
Wk7-8: Turns+wave reading
"""
    elif skill == 'Intermediate':
        plan += """Wk1-2: Bottom turn+speed
Wk3-4: Cutback+top turn
Wk5-6: Wave strategy+lineup
Wk7-8: Flow+bigger waves
"""
    else:
        plan += """Wk1-2: Aerials foundation
Wk3-4: Barrel riding
Wk5-6: Competition skills
Wk7-8: Peak performance
"""

    plan += "\n💧 RECOVERY\nHydrate 3L+ | Sleep 7-9h | Stretch 15min post-surf | SPF 50+ 🤙"
    return plan


@app.route('/api/v1/ai/training-plan', methods=['GET'])
def get_ai_plan():
    user_email = session.get('user', 'anonymous')
    plan = DB['ai_plans'].get(user_email)
    if not plan:
        return jsonify({"error": "No plan generated yet"}), 404
    return jsonify(plan)


# ----------------------------------------------------------------------
# Serve static HTML files (frontend & admin)
# ----------------------------------------------------------------------
@app.route('/')
def index():
    return send_file('index.html')


@app.route('/admin')
@app.route('/admin/')
def admin_page():
    return send_file('admin.html')


# ----------------------------------------------------------------------
# Start server
# ----------------------------------------------------------------------
if __name__ == '__main__':
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = '127.0.0.1'

    port = 5000
    print("=" * 60)
    print("🏄 COX'S BAZAR SURF HUB — ALL IN ONE")
    print("=" * 60)
    print(f"🌐 Public site: http://{local_ip}:{port}")
    print(f"🔐 Admin panel: http://{local_ip}:{port}/admin")
    print(f"   Login: admin@surfhub.com / admin123")
    print(f"🤖 AI keys: Gemini {'✅' if DB['api_keys']['gemini'] else '❌'} | "
          f"Claude {'✅' if DB['api_keys']['anthropic'] else '⚪'} | Built-in ✅")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=port)
