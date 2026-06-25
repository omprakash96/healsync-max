import sys
import django
from django.conf import settings
from django.core.management import execute_from_command_line
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import path
from django.template import Template, Context
from django.template.engine import Engine

# 1. Standalone Configuration
if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY='django-insecure-hospital-ultimate-vitals-fixed-key',
        ROOT_URLCONF=__name__,
        ALLOWED_HOSTS=['*'],
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
            '__main__',
        ],
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': 'hospital.db',
            }
        }
    )

django.setup()
from django.db import models, connection

# Bulletproof Template Engine Initialization
template_engine = Engine()

# 2. Database Model
class Patient(models.Model):
    name = models.CharField(max_length=100)
    age = models.IntegerField()
    gender = models.CharField(max_length=10)
    disease = models.CharField(max_length=200)
    doctor_assigned = models.CharField(max_length=100)
    
    # Vitals Fields
    blood_pressure = models.CharField(max_length=20, default='', blank=True)
    pulse_rate = models.CharField(max_length=20, default='', blank=True)
    height = models.CharField(max_length=20, default='', blank=True)
    weight = models.CharField(max_length=20, default='', blank=True)
    
    # Medical Fields
    medicines = models.TextField(default='', blank=True)
    dawai_khane_ka_tarika = models.TextField(default='', blank=True)
    janch_option = models.TextField(default='', blank=True)
    
    # Billing Fields
    opd_charge = models.IntegerField(default=0)
    admit_charge = models.IntegerField(default=0)
    janch_fees = models.IntegerField(default=0)
    amount_deposited = models.IntegerField(default=0)

    class Meta:
        app_label = '__main__'

# Automatic Table Drop and Recreation to avoid column mismatch errors
with connection.cursor() as cursor:
    cursor.execute("DROP TABLE IF EXISTS __main___patient")
    cursor.execute("""
        CREATE TABLE __main___patient (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(100), age INTEGER, gender VARCHAR(10), disease VARCHAR(200), doctor_assigned VARCHAR(100),
            blood_pressure VARCHAR(20) DEFAULT '', pulse_rate VARCHAR(20) DEFAULT '', height VARCHAR(20) DEFAULT '', weight VARCHAR(20) DEFAULT '',
            medicines TEXT DEFAULT '', dawai_khane_ka_tarika TEXT DEFAULT '', janch_option TEXT DEFAULT '',
            opd_charge INTEGER DEFAULT 0, admit_charge INTEGER DEFAULT 0, janch_fees INTEGER DEFAULT 0, amount_deposited INTEGER DEFAULT 0
        )
    """)

# 3. HTML Master Layout
HTML_LAYOUT = """
<!DOCTYPE html>
<html>
<head>
    <title>HealSync Pro Max Vitals</title>
    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>
    <style>@media print { .no-print { display: none !important; } }</style>
</head>
<body class="bg-gray-900 text-gray-100 flex h-screen overflow-hidden">
    <div class="w-64 bg-gray-800 border-r border-gray-700 p-5 flex flex-col justify-between no-print">
        <div>
            <h1 class="text-2xl font-bold text-blue-500 mb-8">🏥 HealSync MAX</h1>
            <nav class="space-y-2">
                <a href="/" class="block px-4 py-2.5 rounded-lg bg-blue-600 font-medium text-white">📊 Dashboard</a>
                <a href="/add-patient/" class="block px-4 py-2.5 rounded-lg text-gray-400 hover:bg-gray-700 hover:text-white transition">➕ New Admission</a>
            </nav>
        </div>
        <div class="text-xs text-gray-500">v3.5.0 Vitals © 2026</div>
    </div>
    <div class="flex-1 flex flex-col overflow-y-auto">
        <header class="bg-gray-800 h-16 border-b border-gray-700 flex items-center justify-between px-8 no-print">
            <h2 class="text-xl font-semibold">Hospital Management System</h2>
            <span class="text-sm bg-green-500/20 text-green-400 px-3 py-1 rounded-full font-medium">System Active</span>
        </header>
        <main class="p-8">{% block content %}{% endblock %}</main>
    </div>
</body>
</html>
"""

DASHBOARD_HTML = HTML_LAYOUT.replace("{% block content %}{% endblock %}", """
<div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4 mb-8">
    <div class="grid grid-cols-2 gap-4 w-full md:w-auto">
        <div class="bg-gray-800 px-6 py-4 rounded-xl border border-gray-700 min-w-[200px]">
            <p class="text-gray-400 text-xs uppercase tracking-wider">Total Active Patients</p>
            <h3 class="text-2xl font-bold mt-1 text-blue-400">{{ total_patients }}</h3>
        </div>
        <div class="bg-gray-800 px-6 py-4 rounded-xl border border-gray-700 min-w-[200px]">
            <p class="text-gray-400 text-xs uppercase tracking-wider">Total Cash Received</p>
            <h3 class="text-2xl font-bold mt-1 text-emerald-400">₹{{ total_collection }}</h3>
        </div>
    </div>
    
    <form method="GET" action="/" class="w-full md:w-96 flex gap-2">
        <input type="text" name="q" value="{{ query }}" placeholder="Search by Patient Name, Doctor or Disease..." class="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-2 text-white text-sm focus:outline-none focus:border-blue-500">
        <button type="submit" class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm transition">Search</button>
    </form>
</div>

<div class="bg-gray-800 rounded-xl border border-gray-700 overflow-hidden shadow-xl">
    <div class="p-5 border-b border-gray-700 flex justify-between items-center">
        <h3 class="text-lg font-semibold text-gray-200">Patient Registry & Accounts Panel</h3>
        <a href="/add-patient/" class="bg-blue-600 text-sm px-4 py-2 rounded-lg font-medium hover:bg-blue-700 text-white transition">➕ Admit New Patient</a>
    </div>
    <div class="overflow-x-auto">
        <table class="w-full text-left text-sm text-gray-400">
            <thead class="bg-gray-700/50 text-gray-300 text-xs uppercase tracking-wider">
                <tr>
                    <th class="p-4">Patient Info</th>
                    <th class="p-4">Vitals (BP/Pulse)</th>
                    <th class="p-4">Consultant & Disease</th>
                    <th class="p-4">Billing Breakdowns</th>
                    <th class="p-4 text-center">Actions</th>
                </tr>
            </thead>
            <tbody class="divide-y divide-gray-700">
                {% for p in patients %}
                <tr class="hover:bg-gray-700/20 transition">
                    <td class="p-4">
                        <div class="font-semibold text-white">{{ p.name }}</div>
                        <div class="text-xs text-gray-400 mt-0.5">{{ p.age }} Yrs / {{ p.gender }}</div>
                    </td>
                    <td class="p-4 text-xs">
                        <div>BP: <span class="text-amber-400 font-semibold">{% if p.blood_pressure %}{{ p.blood_pressure }}{% else %}--{% endif %}</span></div>
                        <div>Pulse: <span class="text-red-400 font-semibold">{% if p.pulse_rate %}{{ p.pulse_rate }}{% else %}--{% endif %}</span></div>
                    </td>
                    <td class="p-4">
                        <span class="bg-red-500/10 text-red-400 px-2 py-0.5 rounded text-xs font-medium">{{ p.disease }}</span>
                        <div class="text-xs text-gray-300 mt-1">Dr. {{ p.doctor_assigned }}</div>
                    </td>
                    <td class="p-4 text-xs">
                        <div>OPD/Admit: <span class="text-gray-300">₹{{ p.opd_charge }}/₹{{ p.admit_charge }}</span></div>
                        <div>Paid: <span class="text-green-400 font-semibold">₹{{ p.amount_deposited }}</span></div>
                    </td>
                    <td class="p-4 text-center space-x-1 whitespace-nowrap">
                        <a href="/edit-patient/{{ p.id }}/" class="bg-amber-600/20 text-amber-400 border border-amber-500/30 px-2.5 py-1 rounded text-xs font-medium hover:bg-amber-600 hover:text-white transition">Edit</a>
                        <a href="/receipt/{{ p.id }}/" class="bg-blue-600/20 text-blue-400 border border-blue-500/30 px-2.5 py-1 rounded text-xs font-medium hover:bg-blue-600 hover:text-white transition">Print Invoice</a>
                        <a href="/delete-patient/{{ p.id }}/" onclick="return confirm('Delete this record?')" class="bg-red-600/20 text-red-400 border border-red-500/30 px-2.5 py-1 rounded text-xs font-medium hover:bg-red-600 hover:text-white transition">Delete</a>
                    </td>
                </tr>
                {% empty %}
                <tr><td colspan="5" class="p-12 text-center text-gray-500 italic">No patient records found.</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
""")

FORM_HTML = HTML_LAYOUT.replace("{% block content %}{% endblock %}", """
<div class="max-w-3xl bg-gray-800 border border-gray-700 rounded-xl p-6 shadow-2xl mx-auto">
    <h3 class="text-xl font-bold mb-6 text-blue-400">{% if is_edit %}Modify Patient Medical File{% else %}New Patient Enrollment{% endif %}</h3>
    <form method="POST" class="space-y-5">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
                <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Full Name</label>
                <input type="text" name="name" value="{{ p.name }}" required class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500">
            </div>
            <div class="grid grid-cols-2 gap-2">
                <div>
                    <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Age</label>
                    <input type="number" name="age" value="{{ p.age }}" required class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500">
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Gender</label>
                    <select name="gender" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500">
                        <option value="Male" {% if p.gender == 'Male' %}selected{% endif %}>Male</option>
                        <option value="Female" {% if p.gender == 'Female' %}selected{% endif %}>Female</option>
                    </select>
                </div>
            </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
                <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Disease / Diagnosis</label>
                <input type="text" name="disease" value="{{ p.disease }}" required class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500">
            </div>
            <div>
                <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Assign Consultant Doctor</label>
                <input type="text" name="doctor" value="{{ p.doctor_assigned }}" required class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500">
            </div>
        </div>

        <div class="border-t border-gray-700 pt-4">
            <h4 class="text-sm font-semibold text-blue-400 mb-3">🩺 Patient Vitals & Physical Status</h4>
            <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">Blood Pressure (BP)</label>
                    <input type="text" name="bp" value="{{ p.blood_pressure }}" placeholder="e.g. 120/80" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 text-sm">
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">Pulse Rate (Heart)</label>
                    <input type="text" name="pulse" value="{{ p.pulse_rate }}" placeholder="e.g. 72 bpm" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 text-sm">
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">Height</label>
                    <input type="text" name="height" value="{{ p.height }}" placeholder="e.g. 5.6 ft" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 text-sm">
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">Weight</label>
                    <input type="text" name="weight" value="{{ p.weight }}" placeholder="e.g. 65 kg" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-blue-500 text-sm">
                </div>
            </div>
        </div>
        
        <div class="border-t border-gray-700 pt-4 grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
                <h4 class="text-sm font-semibold text-amber-400 mb-3">💊 Medical Prescription Box</h4>
                <div class="space-y-3">
                    <div>
                        <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Dawaiyon ke Naam (Medicines)</label>
                        <textarea name="medicines" rows="2" placeholder="Example: Paracetamol 650mg, Cetirizine" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500 text-sm">{{ p.medicines }}</textarea>
                    </div>
                    <div>
                        <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Dawai Khane Ka Tarika (Khurak / Instructions)</label>
                        <textarea name="tarika" rows="2" placeholder="Example: Subah-Shaam Khane ke baad (1-0-1)" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500 text-sm">{{ p.dawai_khane_ka_tarika }}</textarea>
                    </div>
                </div>
            </div>
            
            <div>
                <h4 class="text-sm font-semibold text-purple-400 mb-3">📋 Lab Investigation & Janch Box</h4>
                <div>
                    <label class="block text-xs font-medium text-gray-400 uppercase tracking-wider mb-1">Janch ka Naam (Blood Test, X-Ray, etc.)</label>
                    <textarea name="janch" rows="5" placeholder="Example: CBC Blood Test, Chest X-Ray, Urine Test" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-blue-500 text-sm">{{ p.janch_option }}</textarea>
                </div>
            </div>
        </div>
        
        <div class="border-t border-gray-700 pt-4">
            <h4 class="text-sm font-semibold text-emerald-400 mb-3">₹ Advanced Billing & Cash Counters</h4>
            <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">OPD Charge (₹)</label>
                    <input type="number" name="opd" value="{{ p.opd_charge|default:0 }}" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white">
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">Admit Charge (₹)</label>
                    <input type="number" name="admit" value="{{ p.admit_charge|default:0 }}" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white">
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">Janch Fees (₹)</label>
                    <input type="number" name="janch_fees" value="{{ p.janch_fees|default:0 }}" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white">
                </div>
                <div>
                    <label class="block text-xs font-medium text-gray-400 mb-1">Amount Deposited (₹)</label>
                    <input type="number" name="deposit" value="{{ p.amount_deposited|default:0 }}" class="w-full bg-gray-900 border border-gray-700 rounded-lg px-3 py-2 text-white bg-emerald-950/20 border-emerald-500/30">
                </div>
            </div>
        </div>

        <div class="pt-4 flex space-x-3">
            <button type="submit" class="flex-1 bg-blue-600 hover:bg-blue-700 text-white font-medium py-2.5 rounded-lg transition shadow-lg">Save Record & Update</button>
            <a href="/" class="px-5 py-2.5 bg-gray-700 text-gray-300 rounded-lg text-center hover:bg-gray-600 transition">Cancel</a>
        </div>
    </form>
</div>
""")

RECEIPT_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Invoice_{{ p.name }}</title>
    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>
    <style>
        body { background-color: #ffffff; color: #000000; }
        @media print { .no-print { display: none !important; } }
    </style>
</head>
<body class="p-8 max-w-3xl mx-auto font-sans">
    <div class="flex justify-between items-start border-b-2 border-gray-300 pb-5">
        <div>
            <h1 class="text-3xl font-bold tracking-tight text-blue-700">HEALSYNC MEDICAL CENTER</h1>
            <p class="text-sm text-gray-600 mt-1">Hospital Road, District Medical Complex</p>
            <p class="text-xs text-gray-500">Phone: +91 98765 43210 | Official Invoice Slip</p>
        </div>
        <div class="text-right">
            <div class="bg-gray-100 p-3 rounded-lg border border-gray-200">
                <span class="text-xs uppercase text-gray-500 block font-bold">Receipt ID</span>
                <span class="text-lg font-mono font-bold text-gray-800">HS-2026-00{{ p.id }}</span>
            </div>
        </div>
    </div>

    <div class="grid grid-cols-2 gap-4 my-6 text-sm">
        <div class="bg-gray-50 p-4 rounded-lg border border-gray-100">
            <h3 class="font-bold text-gray-700 uppercase text-xs tracking-wider mb-2">Patient Details</h3>
            <p class="text-base font-bold text-gray-900">{{ p.name }}</p>
            <p class="text-gray-600 mt-0.5">Age/Sex: {{ p.age }} Yrs / {{ p.gender }}</p>
            <p class="text-gray-600">Diagnosis: <span class="font-semibold text-red-700">{{ p.disease }}</span></p>
        </div>
        <div class="bg-gray-50 p-4 rounded-lg border border-gray-100 text-right">
            <h3 class="font-bold text-gray-700 uppercase text-xs tracking-wider mb-2">Patient Vitals</h3>
            <div class="text-xs text-gray-800 grid grid-cols-2 gap-x-2 text-left mt-1 inline-block">
                <div>BP: <strong>{{ p.blood_pressure|default:"N/A" }}</strong></div>
                <div>Pulse: <strong>{{ p.pulse_rate|default:"N/A" }}</strong></div>
                <div>Height: <strong>{{ p.height|default:"N/A" }}</strong></div>
                <div>Weight: <strong>{{ p.weight|default:"N/A" }}</strong></div>
            </div>
            <p class="text-base font-bold text-gray-900 mt-3">Dr. {{ p.doctor_assigned }}</p>
        </div>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 my-6">
        <div class="border rounded-lg p-4 bg-gray-50/50">
            <h3 class="font-bold text-gray-800 border-b pb-2 mb-2 uppercase text-xs tracking-wider">Rx - Prescribed Medicines</h3>
            <p class="text-sm font-semibold font-mono whitespace-pre-line text-gray-900">{{ p.medicines|default:"No medicines" }}</p>
            
            <h3 class="font-bold text-gray-800 border-b pb-1 mt-4 mb-1 uppercase text-xs tracking-wider">Dawai Khane Ka Tarika</h3>
            <p class="text-xs italic text-blue-800 whitespace-pre-line">{{ p.dawai_khane_ka_tarika|default:"N/A" }}</p>
        </div>
        
        <div class="border rounded-lg p-4 bg-gray-50/50">
            <h3 class="font-bold text-gray-800 border-b pb-2 mb-2 uppercase text-xs tracking-wider">📋 Prescribed Lab Janch (Tests)</h3>
            <p class="text-sm font-mono whitespace-pre-line text-gray-700">{{ p.janch_option|default:"No tests prescribed." }}</p>
        </div>
    </div>

    <div class="my-6">
        <h3 class="font-bold text-gray-800 border-b pb-2 mb-3 uppercase text-xs tracking-wider">Accounting & Settlement</h3>
        <table class="w-full text-left text-sm">
            <thead>
                <tr class="border-b bg-gray-100 text-gray-700 font-bold">
                    <th class="p-2.5">Fee Component</th>
                    <th class="p-2.5 text-right">Amount</th>
                </tr>
            </thead>
            <tbody>
                <tr class="border-b"><td class="p-2.5">OPD Consultation Charges</td><td class="p-2.5 text-right font-mono">₹{{ p.opd_charge }}.00</td></tr>
                <tr class="border-b"><td class="p-2.5">Indoor Hospital Bed / Admit Charges</td><td class="p-2.5 text-right font-mono">₹{{ p.admit_charge }}.00</td></tr>
                <tr class="border-b"><td class="p-2.5">Pathology Lab & Janch Fees</td><td class="p-2.5 text-right font-mono">₹{{ p.janch_fees }}.00</td></tr>
                <tr class="border-b font-bold bg-gray-50"><td class="p-2.5 text-right text-gray-700">Gross Total Amount:</td><td class="p-2.5 text-right text-gray-900 font-mono">₹{{ total_gross }}.00</td></tr>
                <tr class="border-b text-green-700"><td class="p-2.5 text-right font-medium">Total Cash Deposited (Advance):</td><td class="p-2.5 text-right font-bold font-mono">(-) ₹{{ p.amount_deposited }}.00</td></tr>
                <tr class="border-b font-bold text-base bg-blue-50 text-blue-900"><td class="p-2.5 text-right">Net Due Balance:</td><td class="p-2.5 text-right font-mono">₹{{ balance }}.00</td></tr>
            </tbody>
        </table>
    </div>

    <div class="mt-12 flex justify-between items-center pt-5 border-t border-dashed">
        <div class="text-xs text-gray-400">Computer generated invoice receipt.</div>
        <div class="space-x-2 no-print">
            <button onclick="window.print()" class="bg-blue-600 hover:bg-blue-700 text-white font-medium px-5 py-2 rounded-lg text-sm transition shadow-md">Print Receipt (Ctrl+P)</button>
            <a href="/" class="bg-gray-200 hover:bg-gray-300 text-gray-800 font-medium px-5 py-2 rounded-lg text-sm transition inline-block">Back Dashboard</a>
        </div>
    </div>
</body>
</html>
"""

# 4. View Handlers (Explicitly Passing template_engine)
def dashboard(request):
    query = request.GET.get('q', '')
    if query:
        patients = Patient.objects.filter(models.Q(name__icontains=query) | models.Q(disease__icontains=query) | models.Q(doctor_assigned__icontains=query))
    else:
        patients = Patient.objects.all()
        
    total_collection = sum(p.amount_deposited for p in Patient.objects.all())
    
    t = Template(DASHBOARD_HTML, engine=template_engine)
    c = Context({'patients': patients, 'total_patients': Patient.objects.count(), 'total_collection': total_collection, 'query': query})
    return HttpResponse(t.render(c))

def add_patient(request):
    if request.method == 'POST':
        Patient.objects.create(
            name=request.POST.get('name'), age=request.POST.get('age'), gender=request.POST.get('gender'),
            disease=request.POST.get('disease'), doctor_assigned=request.POST.get('doctor'),
            blood_pressure=request.POST.get('bp', ''), pulse_rate=request.POST.get('pulse', ''),
            height=request.POST.get('height', ''), weight=request.POST.get('weight', ''),
            medicines=request.POST.get('medicines', ''), dawai_khane_ka_tarika=request.POST.get('tarika', ''),
            janch_option=request.POST.get('janch', ''), opd_charge=int(request.POST.get('opd', 0) or 0),
            admit_charge=int(request.POST.get('admit', 0) or 0), janch_fees=int(request.POST.get('janch_fees', 0) or 0),
            amount_deposited=int(request.POST.get('deposit', 0) or 0)
        )
        return redirect('dashboard')
    t = Template(FORM_HTML, engine=template_engine)
    return HttpResponse(t.render(Context({'is_edit': False})))

def edit_patient(request, pk):
    try: p = Patient.objects.get(pk=pk)
    except Patient.DoesNotExist: return redirect('dashboard')
        
    if request.method == 'POST':
        p.name = request.POST.get('name')
        p.age = request.POST.get('age')
        p.gender = request.POST.get('gender')
        p.disease = request.POST.get('disease')
        p.doctor_assigned = request.POST.get('doctor')
        p.blood_pressure = request.POST.get('bp', '')
        p.pulse_rate = request.POST.get('pulse', '')
        p.height = request.POST.get('height', '')
        p.weight = request.POST.get('weight', '')
        p.medicines = request.POST.get('medicines', '')
        p.dawai_khane_ka_tarika = request.POST.get('tarika', '')
        p.janch_option = request.POST.get('janch', '')
        p.opd_charge = int(request.POST.get('opd', 0) or 0)
        p.admit_charge = int(request.POST.get('admit', 0) or 0)
        p.janch_fees = int(request.POST.get('janch_fees', 0) or 0)
        p.amount_deposited = int(request.POST.get('deposit', 0) or 0)
        p.save()
        return redirect('dashboard')
        
    t = Template(FORM_HTML, engine=template_engine)
    return HttpResponse(t.render(Context({'p': p, 'is_edit': True})))

def delete_patient(request, pk):
    Patient.objects.filter(pk=pk).delete()
    return redirect('dashboard')

def receipt(request, pk):
    try: p = Patient.objects.get(pk=pk)
    except Patient.DoesNotExist: return redirect('dashboard')
    total_gross = p.opd_charge + p.admit_charge + p.janch_fees
    balance = max(0, total_gross - p.amount_deposited)
    t = Template(RECEIPT_HTML, engine=template_engine)
    return HttpResponse(t.render(Context({'p': p, 'total_gross': total_gross, 'balance': balance})))

# 5. Routing
urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('add-patient/', add_patient, name='add_patient'),
    path('edit-patient/<int:pk>/', edit_patient, name='edit_patient'),
    path('delete-patient/<int:pk>/', delete_patient, name='delete_patient'),
    path('receipt/<int:pk>/', receipt, name='receipt'),
]

if __name__ == '__main__':
    if len(sys.argv) == 1:
        sys.argv.append('runserver')
    execute_from_command_line(sys.argv)