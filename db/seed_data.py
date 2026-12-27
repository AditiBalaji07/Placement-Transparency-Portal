"""Deterministic synthetic DEMONSTRATION DATA seeder for CampusPlacements."""

from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

from config import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME, DEPARTMENTS
from db.database import db_session, init_db
from services.auth import ensure_default_admin

ACADEMIC_YEARS = [
    ("2023-24", 2023, 2024, 0),
    ("2024-25", 2024, 2025, 0),
    ("2025-26", 2025, 2026, 1),
]

DEPT_DESCRIPTIONS = {
    "CS": "Focuses on algorithms, software architecture, databases, cloud systems, and full-stack engineering.",
    "AI & DS": "Combines statistical modeling, data engineering, analytics, and applied artificial intelligence.",
    "AI & ML": "Specializes in machine learning, deep learning, natural language processing, and intelligent systems.",
    "ECE": "Covers VLSI, embedded systems, signal processing, communication networks, and hardware design.",
    "EEE": "Addresses power systems, electrical machines, control engineering, and industrial automation.",
    "IEM": "Integrates operations research, supply chain analytics, quality engineering, and manufacturing strategy.",
    "MECH": "Encompasses CAD/CAM, thermal systems, manufacturing processes, robotics, and automotive design.",
    "CIVIL": "Centers on structural engineering, geotechnical analysis, construction planning, and infrastructure BIM.",
}

# (name, category, description)
SKILLS_CATALOG = [
    # Programming Languages
    ("Python", "Programming Language", "General-purpose programming, scripting, automation, and ML"),
    ("Java", "Programming Language", "Enterprise backend development and object-oriented systems"),
    ("C++", "Programming Language", "Competitive programming, systems, and high-performance apps"),
    ("C", "Programming Language", "Low-level systems and embedded firmware programming"),
    ("SQL", "Programming Language", "Relational querying, joins, indexing, and data analytics"),
    ("JavaScript", "Programming Language", "Frontend interactivity and Node.js backend services"),
    ("R", "Programming Language", "Statistical computing and exploratory analysis"),
    ("Verilog", "Programming Language", "Hardware description language for digital & RTL design"),
    # Technical Skills
    ("DSA", "Technical Skill", "Data Structures and Algorithms problem-solving"),
    ("OOP", "Technical Skill", "Object-Oriented Design and programming principles"),
    ("DBMS", "Technical Skill", "Database design, normalization, and transactions"),
    ("Web Development", "Technical Skill", "Full-stack HTTP, REST APIs, and responsive UI"),
    ("Cloud Fundamentals", "Technical Skill", "AWS/Azure/GCP compute, storage, and deployment basics"),
    ("Statistics", "Technical Skill", "Probability, hypothesis testing, and inference"),
    ("Data Analysis", "Technical Skill", "Cleaning, aggregating, and interpreting structured data"),
    ("Data Visualisation", "Technical Skill", "Executive dashboards, storytelling, and visual encoding"),
    ("Machine Learning Fundamentals", "Technical Skill", "Supervised/unsupervised modeling and evaluation"),
    ("Deep Learning", "Technical Skill", "Neural networks, CNNs, RNNs, and transformer basics"),
    ("Digital Electronics", "Technical Skill", "Logic gates, flip-flops, combinational & sequential circuits"),
    ("Embedded Systems", "Technical Skill", "Firmware, RTOS, sensors, and hardware-software integration"),
    ("VLSI Fundamentals", "Technical Skill", "CMOS design, timing analysis, and ASIC/FPGA flow"),
    ("Microcontrollers", "Technical Skill", "ARM Cortex, STM32, AVR, and peripheral interfacing"),
    ("Signal Processing", "Technical Skill", "DSP filters, FFT, and communication systems"),
    ("Electrical Machines", "Technical Skill", "Transformers, induction motors, and synchronous drives"),
    ("Power Systems", "Technical Skill", "Generation, transmission, protection, and load flow"),
    ("PLC", "Technical Skill", "Programmable Logic Controllers and SCADA automation"),
    ("Electrical Design", "Technical Skill", "Switchgear sizing, SLDs, and panel layouts"),
    ("Control Systems", "Technical Skill", "Feedback loops, PID tuning, and stability analysis"),
    ("Operations Research", "Technical Skill", "Linear programming, optimization, and queuing models"),
    ("Supply Chain Management", "Technical Skill", "Inventory planning, logistics, and vendor coordination"),
    ("Business Analytics", "Technical Skill", "KPI modeling, forecasting, and process insights"),
    ("Quality Management", "Technical Skill", "Six Sigma, SPC, TQM, and lean manufacturing"),
    ("Manufacturing Processes", "Technical Skill", "Machining, casting, CNC, and production workflows"),
    ("Thermodynamics", "Technical Skill", "Heat transfer, cycles, and HVAC fundamentals"),
    ("CAD/CAM", "Technical Skill", "Computer-aided design and manufacturing integration"),
    ("Finite Element Analysis", "Technical Skill", "Structural & thermal stress simulation"),
    ("Quantity Surveying", "Technical Skill", "Cost estimation, BOQ preparation, and tendering"),
    ("Structural Analysis", "Technical Skill", "RCC/steel load analysis and seismic design checks"),
    ("Construction Planning", "Technical Skill", "Scheduling, site safety, and resource tracking"),
    # Tools & Technologies
    ("Git", "Tool & Technology", "Version control, branching, and collaborative workflows"),
    ("Docker", "Tool & Technology", "Containerization and reproducible deployments"),
    ("Pandas", "Tool & Technology", "Python tabular data manipulation library"),
    ("NumPy", "Tool & Technology", "Numerical computing and vectorized arrays"),
    ("TensorFlow", "Tool & Technology", "Deep learning training and inference framework"),
    ("Power BI", "Tool & Technology", "Interactive business intelligence reporting"),
    ("MATLAB", "Tool & Technology", "Simulation, Simulink modeling, and numerical analysis"),
    ("Excel", "Tool & Technology", "Pivot tables, lookup modeling, and macros"),
    ("AutoCAD", "Tool & Technology", "2D/3D engineering drafting and schematics"),
    ("SolidWorks", "Tool & Technology", "3D parametric mechanical modeling and assemblies"),
    ("CATIA", "Tool & Technology", "Advanced surface and automotive CAD modeling"),
    ("STAAD.Pro", "Tool & Technology", "Structural analysis and design software"),
    ("ETABS", "Tool & Technology", "Building system modeling and earthquake engineering"),
    ("Revit", "Tool & Technology", "Building Information Modeling (BIM) workflows"),
    ("ANSYS", "Tool & Technology", "Engineering simulation for FEA and CFD"),
    ("Primavera P6", "Tool & Technology", "Enterprise construction project scheduling"),
    ("SAP ERP", "Tool & Technology", "Enterprise resource planning and material management"),
    # Soft Skills
    ("Communication", "Soft Skill", "Clear technical and business communication"),
    ("Problem Solving", "Soft Skill", "Structured analytical breakdown of ambiguous tasks"),
    ("Teamwork", "Soft Skill", "Cross-functional collaboration and peer ownership"),
    ("Presentation Skills", "Soft Skill", "Stakeholder demos and concise storytelling"),
    ("Analytical Thinking", "Soft Skill", "Data-backed reasoning and root-cause analysis"),
]

# Skill pools per department: (core_skills, secondary_skills)
DEPT_SKILL_POOLS = {
    "CS": (
        ["Python", "Java", "C++", "SQL", "DSA", "OOP", "DBMS", "Web Development", "Git"],
        ["JavaScript", "Cloud Fundamentals", "Docker", "Pandas", "Data Analysis", "Communication", "Problem Solving", "Teamwork"],
    ),
    "AI & DS": (
        ["Python", "SQL", "Statistics", "Data Analysis", "Pandas", "NumPy", "Data Visualisation"],
        ["Power BI", "Machine Learning Fundamentals", "Excel", "R", "Git", "DBMS", "Analytical Thinking", "Presentation Skills", "Communication"],
    ),
    "AI & ML": (
        ["Python", "Machine Learning Fundamentals", "Statistics", "NumPy", "Pandas", "TensorFlow"],
        ["Deep Learning", "SQL", "DSA", "Git", "Docker", "Data Visualisation", "Cloud Fundamentals", "Problem Solving", "Analytical Thinking"],
    ),
    "ECE": (
        ["Digital Electronics", "Embedded Systems", "C", "Verilog", "VLSI Fundamentals", "Microcontrollers"],
        ["Python", "Signal Processing", "MATLAB", "DSA", "Control Systems", "Git", "Problem Solving", "Teamwork", "Communication"],
    ),
    "EEE": (
        ["Electrical Machines", "Power Systems", "MATLAB", "PLC", "Electrical Design"],
        ["Control Systems", "AutoCAD", "Python", "Embedded Systems", "Excel", "Microcontrollers", "Analytical Thinking", "Teamwork", "Communication"],
    ),
    "IEM": (
        ["Operations Research", "Supply Chain Management", "Excel", "SQL", "Business Analytics", "Quality Management"],
        ["Power BI", "SAP ERP", "Data Visualisation", "Statistics", "Python", "Data Analysis", "Presentation Skills", "Communication", "Teamwork"],
    ),
    "MECH": (
        ["AutoCAD", "SolidWorks", "CATIA", "Manufacturing Processes", "Thermodynamics", "CAD/CAM"],
        ["ANSYS", "Finite Element Analysis", "MATLAB", "Excel", "Quality Management", "Python", "Teamwork", "Problem Solving", "Communication"],
    ),
    "CIVIL": (
        ["AutoCAD", "STAAD.Pro", "ETABS", "Revit", "Quantity Surveying", "Structural Analysis"],
        ["Construction Planning", "Primavera P6", "Excel", "Quality Management", "GIS", "Communication", "Teamwork", "Presentation Skills", "Analytical Thinking"],
    ),
}

# Realistic fictional companies (16)
COMPANIES = [
    ("NexaCloud Systems", "IT & Cloud Software", "Cloud-native enterprise software provider building distributed platforms and developer tooling.", "Bengaluru", "https://nexacloud.demo.example", "Super Dream"),
    ("VeriStack Technologies", "IT & Software Services", "Product engineering and enterprise digital transformation firm serving global financial clients.", "Hyderabad", "https://veristack.demo.example", "Dream"),
    ("QuantPulse Analytics", "AI & Data Analytics", "Decision intelligence company specializing in predictive analytics, forecasting, and BI platforms.", "Bengaluru", "https://quantpulse.demo.example", "Super Dream"),
    ("SynapseAI Labs", "Artificial Intelligence", "Applied AI research and engineering lab delivering NLP, vision, and MLOps solutions.", "Bengaluru", "https://synapseai.demo.example", "Marquee"),
    ("ByteCraft Mobility", "Product Engineering", "Consumer fintech and mobility SaaS firm building high-throughput mobile and web systems.", "Pune", "https://bytecraft.demo.example", "Dream"),
    ("SilicoCore Semiconductors", "Semiconductors & VLSI", "Fabless chip design firm focused on SoC verification, RTL engineering, and low-power ASICs.", "Bengaluru", "https://silicocore.demo.example", "Super Dream"),
    ("EmbedLogic Systems", "Embedded & IoT", "Automotive and industrial IoT firmware provider building real-time embedded controllers.", "Chennai", "https://embedlogic.demo.example", "Dream"),
    ("VoltGrid Power Corp", "Power & Energy", "Power transmission, substation engineering, and renewable grid integration specialist.", "Bengaluru", "https://voltgrid.demo.example", "Dream"),
    ("ElectroMotion Automation", "Industrial Automation", "PLC, SCADA, and smart factory drive systems engineering company.", "Pune", "https://electromotion.demo.example", "Standard"),
    ("OptiFlow Consulting", "Consulting & Operations", "Operations analytics and supply chain advisory helping manufacturers optimize throughput.", "Mumbai", "https://optiflow.demo.example", "Dream"),
    ("ChainMetrics Logistics", "Supply Chain & Logistics", "Tech-enabled logistics and inventory optimization platform for retail and industrial networks.", "Gurugram", "https://chainmetrics.demo.example", "Standard"),
    ("TorqueWorks Automotive", "Automotive & Manufacturing", "EV powertrain, chassis design, and precision manufacturing engineering company.", "Chennai", "https://torqueworks.demo.example", "Dream"),
    ("ApexMech Precision", "Mechanical Engineering", "Heavy machinery, CNC fabrication, and industrial thermal systems manufacturer.", "Coimbatore", "https://apexmech.demo.example", "Standard"),
    ("Skyline InfraBuild", "Civil & Infrastructure", "Structural engineering, metro transit, and commercial high-rise construction consultancy.", "Bengaluru", "https://skylineinfra.demo.example", "Dream"),
    ("TerraCore CivilTech", "Construction & BIM", "Smart urban infrastructure firm specializing in BIM modeling, quantity surveying, and site delivery.", "Hyderabad", "https://terracore.demo.example", "Standard"),
    ("Stratos Digital Bank", "FinTech", "Digital banking platform investing in resilient backend architecture, data science, and risk modeling.", "Mumbai", "https://stratosbank.demo.example", "Marquee"),
]

FIRST_NAMES = [
    "Aarav", "Aditi", "Akshay", "Ananya", "Arjun", "Bhavna", "Chirag", "Deepika",
    "Dev", "Divya", "Gaurav", "Harsh", "Ishaan", "Kavya", "Karthik", "Kriti",
    "Manav", "Meera", "Nikhil", "Nisha", "Pranav", "Priya", "Rahul", "Rhea",
    "Rohan", "Sahana", "Sanjay", "Shreya", "Siddharth", "Sneha", "Tanvi", "Varun",
    "Vedant", "Vidya", "Vikram", "Yash", "Aishwarya", "Raghav", "Neha", "Kiran",
    "Suhas", "Pooja", "Abhishek", "Swati", "Mayank", "Rashmi", "Tejas", "Ankita",
]

LAST_NAMES = [
    "Nair", "Sharma", "Kulkarni", "Rao", "Iyer", "Patel", "Menon", "Reddy",
    "Joshi", "Verma", "Bhat", "Desai", "Gupta", "Shetty", "Hegde", "Kapoor",
    "Mishra", "Sinha", "Choudhary", "Pillai", "Kamat", "Gowda", "Agarwal", "Banerjee",
]

# Department realistic stats targets (placement prob, avg package LPA, spread)
DEPT_PROFILE = {
    "CS": {"place_prob": 0.90, "pkg_mean": 11.8, "pkg_std": 4.2, "pkg_min": 5.5, "pkg_max": 28.0},
    "AI & ML": {"place_prob": 0.87, "pkg_mean": 12.2, "pkg_std": 4.0, "pkg_min": 6.0, "pkg_max": 26.5},
    "AI & DS": {"place_prob": 0.84, "pkg_mean": 10.6, "pkg_std": 3.4, "pkg_min": 5.2, "pkg_max": 22.0},
    "ECE": {"place_prob": 0.78, "pkg_mean": 8.9, "pkg_std": 3.0, "pkg_min": 4.5, "pkg_max": 19.5},
    "IEM": {"place_prob": 0.75, "pkg_mean": 7.8, "pkg_std": 2.3, "pkg_min": 4.2, "pkg_max": 14.5},
    "EEE": {"place_prob": 0.71, "pkg_mean": 7.2, "pkg_std": 2.1, "pkg_min": 4.0, "pkg_max": 13.5},
    "MECH": {"place_prob": 0.67, "pkg_mean": 6.5, "pkg_std": 1.8, "pkg_min": 3.8, "pkg_max": 11.8},
    "CIVIL": {"place_prob": 0.62, "pkg_mean": 5.8, "pkg_std": 1.5, "pkg_min": 3.5, "pkg_max": 10.2},
}

# Mapping company -> preferred departments, typical role, salary range, rounds, and eligibility specs
COMPANY_DRIVE_BLUEPRINTS = [
    {
        "company": "SynapseAI Labs",
        "role": "Machine Learning Engineer",
        "location": "Bengaluru",
        "depts": ["CS", "AI & ML", "AI & DS"],
        "pkg": (16.0, 26.5),
        "disclosed": 1,
        "vacancies": 6,
        "rounds": "Online Coding & ML Quiz|Technical Interview 1|Technical Interview 2|HR Interview",
        "min_cgpa": 7.5,
        "tenth": 70.0,
        "twelfth": 70.0,
        "backlogs": 0,
        "hist_cgpa": 8.4,
        "hist_src": "Historical Shortlist",
        "hist_note": "In synthetic 2024–25 records, shortlisted candidates generally held CGPA >= 8.4.",
        "official_note": "Official minimum eligibility specified in drive notice (demo).",
        "req_langs": "Python, C++, SQL",
        "req_skills": "Machine Learning Fundamentals, Statistics, DSA, Deep Learning",
        "pref_tools": "TensorFlow, NumPy, Pandas, Git, Docker",
        "subjects": "Linear Algebra, Probability & Statistics, Algorithms, Machine Learning",
    },
    {
        "company": "Stratos Digital Bank",
        "role": "Software Development Engineer",
        "location": "Mumbai",
        "depts": ["CS", "AI & DS", "AI & ML", "ECE"],
        "pkg": (14.0, 24.0),
        "disclosed": 1,
        "vacancies": 8,
        "rounds": "Aptitude Test|Coding Assessment|Technical Interview|HR Interview",
        "min_cgpa": 7.0,
        "tenth": 70.0,
        "twelfth": 70.0,
        "backlogs": 0,
        "hist_cgpa": 8.1,
        "hist_src": "Historical Shortlist",
        "hist_note": "Based on previous synthetic drive shortlisting distributions.",
        "official_note": "Minimum eligibility stated by recruiter (demo policy).",
        "req_langs": "Java, Python, SQL",
        "req_skills": "DSA, OOP, DBMS, Web Development, Cloud Fundamentals",
        "pref_tools": "Git, Docker",
        "subjects": "Operating Systems, DBMS, Computer Networks, DSA",
    },
    {
        "company": "NexaCloud Systems",
        "role": "Cloud Backend Engineer",
        "location": "Bengaluru",
        "depts": ["CS", "AI & DS", "AI & ML", "ECE"],
        "pkg": (11.5, 17.5),
        "disclosed": 1,
        "vacancies": 12,
        "rounds": "Coding Assessment|Technical Interview 1|System Design Discussion|HR Interview",
        "min_cgpa": 7.0,
        "tenth": 65.0,
        "twelfth": 65.0,
        "backlogs": 0,
        "hist_cgpa": 7.8,
        "hist_src": "Historical Shortlist",
        "hist_note": "Demo historical trend across last two synthetic placement cycles.",
        "official_note": "No active backlogs allowed at the time of application (demo).",
        "req_langs": "Python, Java, SQL, JavaScript",
        "req_skills": "DSA, OOP, DBMS, Web Development, Cloud Fundamentals",
        "pref_tools": "Git, Docker",
        "subjects": "Computer Networks, OS, Distributed Systems, DBMS",
    },
    {
        "company": "QuantPulse Analytics",
        "role": "Data Analyst / Associate Data Scientist",
        "location": "Bengaluru",
        "depts": ["AI & DS", "AI & ML", "CS", "IEM"],
        "pkg": (9.5, 15.0),
        "disclosed": 1,
        "vacancies": 10,
        "rounds": "Aptitude Test|SQL & Case Assessment|Technical Interview|HR Interview",
        "min_cgpa": 6.8,
        "tenth": 65.0,
        "twelfth": 65.0,
        "backlogs": 0,
        "hist_cgpa": 7.6,
        "hist_src": "Historical Shortlist",
        "hist_note": "Derived from synthetic prior shortlist records (not an official cutoff).",
        "official_note": "Official minimum eligibility as listed in job description (demo).",
        "req_langs": "Python, SQL, R",
        "req_skills": "Statistics, Data Analysis, Data Visualisation, Business Analytics",
        "pref_tools": "Pandas, NumPy, Power BI, Excel",
        "subjects": "Probability & Statistics, DBMS, Data Mining, Operations Research",
    },
    {
        "company": "VeriStack Technologies",
        "role": "Associate Software Engineer",
        "location": "Hyderabad",
        "depts": ["CS", "AI & DS", "AI & ML", "ECE", "EEE", "IEM"],
        "pkg": (6.5, 9.8),
        "disclosed": 1,
        "vacancies": 22,
        "rounds": "Aptitude Test|Coding Assessment|Technical Interview|HR Interview",
        "min_cgpa": 6.0,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 1,
        "hist_cgpa": 7.0,
        "hist_src": "Estimated / Unverified",
        "hist_note": "Indicative estimate only; recruiter has not published an official shortlist cutoff.",
        "official_note": "Up to 1 active backlog allowed during initial screening (demo).",
        "req_langs": "Java, Python, SQL",
        "req_skills": "OOP, DBMS, DSA, Web Development",
        "pref_tools": "Git, Excel",
        "subjects": "OOP, DBMS, Software Engineering, Data Structures",
    },
    {
        "company": "ByteCraft Mobility",
        "role": "Full-Stack Developer",
        "location": "Pune",
        "depts": ["CS", "AI & DS", "AI & ML"],
        "pkg": (9.0, 14.0),
        "disclosed": 1,
        "vacancies": 8,
        "rounds": "Coding Assessment|Take-Home Project Review|Technical Interview|HR Interview",
        "min_cgpa": 6.5,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 0,
        "hist_cgpa": None,
        "hist_src": "Not Disclosed",
        "hist_note": "Historical shortlist cutoff is not disclosed by the recruiter.",
        "official_note": "Emphasis on portfolio projects and full-stack readiness (demo).",
        "req_langs": "JavaScript, Python, SQL",
        "req_skills": "Web Development, DSA, DBMS, OOP",
        "pref_tools": "Git, Docker",
        "subjects": "Web Technologies, DBMS, Computer Networks",
    },
    {
        "company": "SilicoCore Semiconductors",
        "role": "RTL Design & Verification Engineer",
        "location": "Bengaluru",
        "depts": ["ECE", "EEE"],
        "pkg": (11.0, 19.0),
        "disclosed": 1,
        "vacancies": 7,
        "rounds": "Core Technical Test|Technical Interview 1|Technical Interview 2|HR Interview",
        "min_cgpa": 7.2,
        "tenth": 70.0,
        "twelfth": 70.0,
        "backlogs": 0,
        "hist_cgpa": 8.0,
        "hist_src": "Historical Shortlist",
        "hist_note": "Past synthetic shortlisting skewed toward strong digital electronics scores.",
        "official_note": "Official minimum eligibility criteria from drive brief (demo).",
        "req_langs": "Verilog, C, Python",
        "req_skills": "Digital Electronics, VLSI Fundamentals, Embedded Systems",
        "pref_tools": "MATLAB, Git",
        "subjects": "Digital Logic, CMOS VLSI, Computer Architecture, Signals",
    },
    {
        "company": "EmbedLogic Systems",
        "role": "Embedded Firmware Engineer",
        "location": "Chennai",
        "depts": ["ECE", "EEE", "CS"],
        "pkg": (7.2, 11.5),
        "disclosed": 1,
        "vacancies": 9,
        "rounds": "Aptitude & C Test|Technical Interview|HR Interview",
        "min_cgpa": 6.5,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 0,
        "hist_cgpa": 7.2,
        "hist_src": "Historical Shortlist",
        "hist_note": "Approximate historical threshold from synthetic campus data.",
        "official_note": "Hands-on microcontroller project knowledge strongly preferred (demo).",
        "req_langs": "C, C++, Python",
        "req_skills": "Embedded Systems, Microcontrollers, Digital Electronics",
        "pref_tools": "Git, MATLAB",
        "subjects": "Microprocessors, Embedded C, Real-Time OS, Control Systems",
    },
    {
        "company": "VoltGrid Power Corp",
        "role": "Graduate Electrical Engineer",
        "location": "Bengaluru",
        "depts": ["EEE", "ECE"],
        "pkg": (6.2, 10.5),
        "disclosed": 1,
        "vacancies": 10,
        "rounds": "Aptitude & Core Test|Group Discussion|Technical Interview|HR Interview",
        "min_cgpa": 6.5,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 0,
        "hist_cgpa": 7.1,
        "hist_src": "Historical Shortlist",
        "hist_note": "Demo historical trend from previous placement seasons.",
        "official_note": "Must be willing to travel to substation/project sites (demo).",
        "req_langs": "Python",
        "req_skills": "Power Systems, Electrical Machines, Electrical Design, Control Systems",
        "pref_tools": "MATLAB, AutoCAD, Excel",
        "subjects": "Power System Analysis, Electrical Machines, Switchgear & Protection",
    },
    {
        "company": "ElectroMotion Automation",
        "role": "Automation & PLC Engineer",
        "location": "Pune",
        "depts": ["EEE", "ECE", "MECH", "IEM"],
        "pkg": (5.2, 8.2),
        "disclosed": 1,
        "vacancies": 8,
        "rounds": "Aptitude Test|Technical Interview|HR Interview",
        "min_cgpa": 6.0,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 1,
        "hist_cgpa": None,
        "hist_src": "Not Disclosed",
        "hist_note": "No verified historical shortlisting cutoff available.",
        "official_note": "1 active backlog permitted; must clear prior to joining (demo).",
        "req_langs": "C",
        "req_skills": "PLC, Control Systems, Electrical Machines, Electrical Design",
        "pref_tools": "MATLAB, AutoCAD, Excel",
        "subjects": "Industrial Automation, Control Engineering, Power Electronics",
    },
    {
        "company": "OptiFlow Consulting",
        "role": "Business & Operations Analyst",
        "location": "Mumbai",
        "depts": ["IEM", "AI & DS", "CS", "MECH"],
        "pkg": (7.5, 12.2),
        "disclosed": 1,
        "vacancies": 9,
        "rounds": "Aptitude & Case Test|Group Discussion|Case Interview|HR Interview",
        "min_cgpa": 6.5,
        "tenth": 65.0,
        "twelfth": 65.0,
        "backlogs": 0,
        "hist_cgpa": 7.4,
        "hist_src": "Historical Shortlist",
        "hist_note": "Synthetic shortlisting history across business analyst roles.",
        "official_note": "Strong analytical communication and structured reasoning required (demo).",
        "req_langs": "SQL, Python",
        "req_skills": "Operations Research, Business Analytics, Supply Chain Management, Quality Management",
        "pref_tools": "Excel, Power BI, SAP ERP",
        "subjects": "Operations Research, Supply Chain, Engineering Economics, Statistics",
    },
    {
        "company": "ChainMetrics Logistics",
        "role": "Supply Chain Analyst",
        "location": "Gurugram",
        "depts": ["IEM", "MECH", "CIVIL"],
        "pkg": (5.5, 8.8),
        "disclosed": 1,
        "vacancies": 8,
        "rounds": "Aptitude Test|Group Discussion|Technical Interview|HR Interview",
        "min_cgpa": 6.0,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 1,
        "hist_cgpa": 6.6,
        "hist_src": "Estimated / Unverified",
        "hist_note": "Estimated from prior applicant pool; not confirmed by recruiter.",
        "official_note": "Official minimum eligibility criteria (demo).",
        "req_langs": "SQL",
        "req_skills": "Supply Chain Management, Operations Research, Quality Management, Data Analysis",
        "pref_tools": "Excel, SAP ERP, Power BI",
        "subjects": "Logistics, Inventory Control, Lean Management, Statistics",
    },
    {
        "company": "TorqueWorks Automotive",
        "role": "Design & CAE Engineer",
        "location": "Chennai",
        "depts": ["MECH", "EEE", "IEM"],
        "pkg": (6.5, 11.2),
        "disclosed": 1,
        "vacancies": 9,
        "rounds": "Core Mechanical Test|CAD Practical Review|Technical Interview|HR Interview",
        "min_cgpa": 6.5,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 0,
        "hist_cgpa": 7.3,
        "hist_src": "Historical Shortlist",
        "hist_note": "Derived from synthetic prior recruitment drives.",
        "official_note": "Portfolio of CAD assemblies or BAJA/SAE projects encouraged (demo).",
        "req_langs": "Python",
        "req_skills": "CAD/CAM, Manufacturing Processes, Thermodynamics, Finite Element Analysis",
        "pref_tools": "SolidWorks, CATIA, AutoCAD, ANSYS",
        "subjects": "Machine Design, Thermodynamics, Strength of Materials, Manufacturing",
    },
    {
        "company": "ApexMech Precision",
        "role": "Graduate Production Engineer",
        "location": "Coimbatore",
        "depts": ["MECH", "IEM"],
        "pkg": (4.5, 7.2),
        "disclosed": 1,
        "vacancies": 11,
        "rounds": "Aptitude Test|Technical Interview|HR Interview",
        "min_cgpa": 6.0,
        "tenth": 55.0,
        "twelfth": 55.0,
        "backlogs": 1,
        "hist_cgpa": None,
        "hist_src": "Not Disclosed",
        "hist_note": "Recruiter does not publish historical shortlist cutoffs.",
        "official_note": "Minimum eligibility criteria from drive announcement (demo).",
        "req_langs": "",
        "req_skills": "Manufacturing Processes, CAD/CAM, Quality Management, Thermodynamics",
        "pref_tools": "AutoCAD, SolidWorks, Excel",
        "subjects": "Manufacturing Technology, Metrology, Industrial Engineering",
    },
    {
        "company": "Skyline InfraBuild",
        "role": "Structural Design Engineer",
        "location": "Bengaluru",
        "depts": ["CIVIL"],
        "pkg": (5.5, 9.8),
        "disclosed": 1,
        "vacancies": 7,
        "rounds": "Core Civil Test|Technical Interview|HR Interview",
        "min_cgpa": 6.5,
        "tenth": 60.0,
        "twelfth": 60.0,
        "backlogs": 0,
        "hist_cgpa": 7.2,
        "hist_src": "Historical Shortlist",
        "hist_note": "Synthetic historical average of shortlisted Civil applicants.",
        "official_note": "Strong fundamentals in RCC and steel design expected (demo).",
        "req_langs": "",
        "req_skills": "Structural Analysis, Quantity Surveying, Construction Planning",
        "pref_tools": "AutoCAD, STAAD.Pro, ETABS, Revit",
        "subjects": "Structural Analysis, Design of RCC Structures, Geotechnical Engg",
    },
    {
        "company": "TerraCore CivilTech",
        "role": "BIM & Quantity Survey Engineer",
        "location": "Hyderabad",
        "depts": ["CIVIL", "IEM"],
        "pkg": (4.2, 6.8),
        "disclosed": 1,
        "vacancies": 9,
        "rounds": "Aptitude & Estimation Test|Group Discussion|Technical Interview|HR Interview",
        "min_cgpa": 6.0,
        "tenth": 55.0,
        "twelfth": 55.0,
        "backlogs": 1,
        "hist_cgpa": None,
        "hist_src": "Not Disclosed",
        "hist_note": "Historical shortlisting cutoff unavailable.",
        "official_note": "Official minimum eligibility criteria for 2026 batch (demo).",
        "req_langs": "",
        "req_skills": "Quantity Surveying, Construction Planning, Structural Analysis, Quality Management",
        "pref_tools": "AutoCAD, Revit, Primavera P6, Excel",
        "subjects": "Estimation & Costing, Construction Management, BIM Fundamentals",
    },
]

# Upcoming / active drives for 2025-26 season (anchored near late Dec 2026 / Q1 2027)
UPCOMING_DRIVE_SPECS = [
    ("NexaCloud Systems", "Platform & DevOps Engineer", "Active", -5, 10, 18, True, 12.0, 18.0, 6),
    ("QuantPulse Analytics", "Junior Data Scientist", "Active", -3, 14, 24, False, None, None, 8),
    ("SynapseAI Labs", "AI Research Associate", "Upcoming", 4, 22, 34, True, 18.0, 28.0, 4),
    ("SilicoCore Semiconductors", "Physical Design Engineer", "Upcoming", 8, 28, 42, True, 12.0, 19.5, 5),
    ("TorqueWorks Automotive", "EV Thermal Systems Engineer", "Upcoming", 12, 32, 48, False, None, None, 6),
    ("Skyline InfraBuild", "Site & Structural Engineer", "Upcoming", 15, 36, 52, True, 5.8, 9.6, 8),
    ("OptiFlow Consulting", "Supply Chain Analytics Trainee", "Upcoming", 18, 40, 56, True, 8.0, 12.5, 7),
    ("VoltGrid Power Corp", "Smart Grid Systems Engineer", "Upcoming", 22, 45, 62, False, None, None, 5),
]

CAREER_GUIDANCE_ROWS = [
    # CS
    ("CS", "Software Development Engineer", "IT & Cloud Software",
     "Python, Java, C++, SQL, JavaScript",
     "DSA, OOP, DBMS, Web Development, Cloud Fundamentals, System Design Basics",
     "Data Structures, Algorithms, Operating Systems, DBMS, Computer Networks",
     "Timed coding rounds, tree/graph/DP problems, API design, SQL joins, behavioral STAR stories",
     "Build 2 full-stack projects on Git, practice 150+ structured DSA problems, containerize an app with Docker."),
    ("CS", "Cloud Backend Engineer", "IT & Cloud Software",
     "Python, Java, SQL",
     "OOP, DBMS, Web Development, Cloud Fundamentals, Docker, REST APIs",
     "Operating Systems, Distributed Systems, Computer Networks, DBMS",
     "Concurrency, database indexing, caching strategies, debugging production logs, Linux basics",
     "Deploy a microservice with CI/CD, study AWS/GCP core services, practice SQL query optimization."),
    # AI & DS
    ("AI & DS", "Data Analyst / Associate Data Scientist", "AI & Data Analytics",
     "Python, SQL, R",
     "Statistics, Data Analysis, Data Visualisation, Machine Learning Fundamentals, Business Analytics",
     "Probability & Statistics, DBMS, Linear Algebra, Data Mining",
     "SQL window functions, A/B testing scenarios, KPI metric design, exploratory case studies, dashboard critique",
     "Master Pandas/NumPy pipelines, build Power BI or Plotly dashboards, explain insights to non-technical audiences."),
    ("AI & DS", "BI & Analytics Engineer", "Consulting & Operations",
     "SQL, Python",
     "Data Analysis, Data Visualisation, Business Analytics, DBMS, Statistics",
     "Data Warehousing, Probability, Engineering Economics, DBMS",
     "Star schema modeling, cohort retention analysis, Excel pivot modeling, business case storytelling",
     "Create an end-to-end ETL + BI portfolio project and sharpen presentation clarity with executive summaries."),
    # AI & ML
    ("AI & ML", "Machine Learning Engineer", "Artificial Intelligence",
     "Python, SQL, C++",
     "Machine Learning Fundamentals, Deep Learning, Statistics, DSA, Cloud Fundamentals",
     "Linear Algebra, Calculus, Probability & Statistics, Optimization, Algorithms",
     "Bias-variance tradeoff, model evaluation metrics, feature engineering, transformer intuition, live coding",
     "Train and evaluate models with scikit-learn and TensorFlow, track experiments, deploy an inference API."),
    ("AI & ML", "Applied AI Developer", "IT & Cloud Software",
     "Python, SQL, JavaScript",
     "Machine Learning Fundamentals, Deep Learning, Web Development, Docker, Git",
     "Machine Learning, NLP Fundamentals, Software Engineering, DBMS",
     "Prompt/evaluation design, latency vs accuracy tradeoffs, API integration, Python debugging",
     "Build a grounded AI web application with clear evaluation metrics and reproducible packaging."),
    # ECE
    ("ECE", "RTL Design & Verification Engineer", "Semiconductors & VLSI",
     "Verilog, C, Python",
     "Digital Electronics, VLSI Fundamentals, Embedded Systems, Signal Processing",
     "Digital Logic Design, CMOS VLSI, Computer Architecture, Static Timing Analysis",
     "FSM design, setup/hold timing violations, Verilog coding exercises, logic simplification",
     "Simulate digital blocks using open-source RTL tools, revise sequential circuits, document verification testbenches."),
    ("ECE", "Embedded Firmware Engineer", "Embedded & IoT",
     "C, C++, Python",
     "Embedded Systems, Microcontrollers, Digital Electronics, Control Systems",
     "Microprocessors, Real-Time Operating Systems, Computer Organization, Interfacing Protocols (I2C/SPI/UART)",
     "Pointer arithmetic, volatile/static keywords, interrupt handling, debugging hardware-software issues",
     "Build a microcontroller sensor telemetry project using Git and practice bare-metal C programming."),
    # EEE
    ("EEE", "Graduate Electrical Engineer", "Power & Energy",
     "Python",
     "Power Systems, Electrical Machines, Electrical Design, Control Systems",
     "Power System Analysis, Electrical Machines, Switchgear & Protection, Power Electronics",
     "Transformer losses, motor starting methods, fault calculations, protection relay coordination, single-line diagrams",
     "Practice MATLAB/Simulink simulations, review IEC/IS standards basics, strengthen AutoCAD electrical drafting."),
    ("EEE", "Automation & PLC Engineer", "Industrial Automation",
     "C, Python",
     "PLC, Control Systems, Electrical Machines, Electrical Design, Embedded Systems",
     "Industrial Automation, Control Engineering, Instrumentation, Power Electronics",
     "Ladder logic scenarios, PID tuning, sensor/actuator selection, VFD troubleshooting, safety interlocks",
     "Build PLC ladder logic simulations, study SCADA fundamentals, and review industrial instrumentation diagrams."),
    # IEM
    ("IEM", "Business & Operations Analyst", "Consulting & Operations",
     "SQL, Python",
     "Operations Research, Business Analytics, Supply Chain Management, Quality Management, Data Visualisation",
     "Operations Research, Supply Chain Management, Probability & Statistics, Engineering Economics",
     "Guesstimates, bottleneck/throughput cases, inventory EOQ tradeoffs, SQL queries, group discussions",
     "Master advanced Excel & Power BI, document a process-improvement case study using Lean/Six Sigma principles."),
    ("IEM", "Supply Chain Analyst", "Supply Chain & Logistics",
     "SQL",
     "Supply Chain Management, Operations Research, Quality Management, Data Analysis",
     "Logistics Planning, Inventory Management, Lean Manufacturing, Production Planning",
     "Forecasting accuracy (MAPE/RMSE), safety stock calculation, vendor scorecard design, ERP workflow questions",
     "Learn SAP ERP fundamentals, practice Excel solver optimization, and prepare data-backed operational stories."),
    # MECH
    ("MECH", "Design & CAE Engineer", "Automotive & Manufacturing",
     "Python",
     "CAD/CAM, Finite Element Analysis, Thermodynamics, Manufacturing Processes",
     "Machine Design, Strength of Materials, Engineering Mechanics, Thermodynamics, Fluid Mechanics",
     "GD&T tolerances, material selection, free-body diagrams, CAD assembly walkthrough, heat transfer basics",
     "Maintain a portfolio in SolidWorks/CATIA/ANSYS, understand EV thermal basics, and practice stress analysis."),
    ("MECH", "Graduate Production Engineer", "Mechanical Engineering",
     "Python",
     "Manufacturing Processes, CAD/CAM, Quality Management, Thermodynamics",
     "Manufacturing Technology, Metrology & Inspection, Industrial Engineering, Production Planning",
     "CNC machining parameters, welding/casting defects, SPC control charts, Kaizen & 5S shop-floor scenarios",
     "Revise AutoCAD drafting, quality management tools (FMEA, Pareto), and document any plant internship learnings."),
    # CIVIL
    ("CIVIL", "Structural Design Engineer", "Civil & Infrastructure",
     "",
     "Structural Analysis, Quantity Surveying, Construction Planning, Quality Management",
     "Structural Analysis, Design of RCC & Steel Structures, Geotechnical Engineering, Concrete Technology",
     "Shear force & bending moment diagrams, IS 456 clauses, load combinations, soil bearing capacity, foundation types",
     "Build sample multi-storey models in ETABS & STAAD.Pro, check reinforcement detailing in AutoCAD."),
    ("CIVIL", "BIM & Quantity Survey Engineer", "Construction & BIM",
     "",
     "Quantity Surveying, Construction Planning, Structural Analysis, Quality Management",
     "Estimation & Costing, Construction Management, Surveying, Building Materials",
     "BOQ rate analysis, bar bending schedules, Gantt/CPM critical path calculation, site safety & quality checklists",
     "Practice Revit BIM workflows, Primavera P6 scheduling, and Excel-based cost estimation templates."),
]

ANNOUNCEMENTS = [
    ("NexaCloud Systems — Applications Open (Demo)", "Upcoming Drive",
     "Online applications for the Platform & DevOps Engineer role (2025–26 batch) are now active. Eligible branches: CS, AI & DS, AI & ML, ECE. Check eligibility criteria before applying.", -4),
    ("QuantPulse Analytics — Junior Data Scientist Drive", "Upcoming Drive",
     "Applications are currently open for the Junior Data Scientist profile. Compensation is marked 'Not Disclosed' pending official confirmation from the recruiter (demonstration record).", -2),
    ("2025–26 Mid-Season Placement Transparency Report Published", "Placement Update",
     "Updated department-wise and skill-wise synthetic analytics are now available on the portal. Students and parents can download CSV and PDF summaries from the Reports section.", -8),
    ("Pre-Placement Technical Prep Workshop Series", "Workshop",
     "Department-specific mock interviews and skill refreshers for CS, AI & ML, ECE, EEE, IEM, MECH, and CIVIL will run throughout January 2027 (demo schedule).", -10),
    ("Cutoff Transparency Policy Reminder", "Policy",
     "Official minimum eligibility requirements are always distinguished from historical shortlisting cutoffs and unverified estimates. Never rely on unverified figures as official rules.", -14),
    ("Phase-1 Results Summary (Demo Batch 2025–26)", "Result",
     "Synthetic demonstration offers across Marquee, Super Dream, and Dream tiers have been recorded and reflected dynamically in all portal charts.", -18),
]


def _pick_skills(rng: random.Random, dept_code: str, placed: bool) -> list[tuple[str, str]]:
    core, secondary = DEPT_SKILL_POOLS[dept_code]
    # Ensure diverse, non-uniform skill sets per student (never identical profiles)
    core_count = rng.randint(4, len(core)) if placed else rng.randint(2, max(3, len(core) - 2))
    sec_count = rng.randint(2, 5) if placed else rng.randint(1, 3)

    chosen = set(rng.sample(core, k=min(core_count, len(core))))
    available_sec = [s for s in secondary if s != "GIS" and s not in chosen]
    chosen.update(rng.sample(available_sec, k=min(sec_count, len(available_sec))))

    result = []
    for sk in sorted(chosen):
        if placed:
            prof = rng.choices(["Beginner", "Intermediate", "Advanced"], weights=[12, 50, 38])[0]
        else:
            prof = rng.choices(["Beginner", "Intermediate", "Advanced"], weights=[38, 48, 14])[0]
        result.append((sk, prof))
    return result


def seed_database(db_path: Path | None = None, force: bool = False) -> bool:
    """Seed the SQLite database with deterministic synthetic DEMONSTRATION DATA.

    Returns True if data was inserted, False if the database was already populated.
    """
    init_db(db_path)
    ensure_default_admin(DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD, db_path=db_path)

    with db_session(db_path) as conn:
        existing_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        if existing_students > 0 and not force:
            return False

        if force:
            for tbl in [
                "offers", "applications", "eligibility_criteria", "placement_drives",
                "student_skills", "students", "skills", "companies",
                "departments", "academic_years", "announcements", "career_guidance",
            ]:
                conn.execute(f"DELETE FROM {tbl}")

        rng = random.Random(20261227)
        today = date(2026, 12, 27)

        # 1. Academic years
        year_ids: dict[str, int] = {}
        for label, start_y, end_y, is_curr in ACADEMIC_YEARS:
            cur = conn.execute(
                "INSERT INTO academic_years (year_label, start_year, end_year, is_current) VALUES (?, ?, ?, ?)",
                (label, start_y, end_y, is_curr),
            )
            year_ids[label] = cur.lastrowid

        # 2. Departments
        dept_ids: dict[str, int] = {}
        for code, name in DEPARTMENTS:
            cur = conn.execute(
                "INSERT INTO departments (code, name, description) VALUES (?, ?, ?)",
                (code, name, DEPT_DESCRIPTIONS[code]),
            )
            dept_ids[code] = cur.lastrowid

        # 3. Skills
        skill_ids: dict[str, int] = {}
        for name, cat, desc in SKILLS_CATALOG:
            cur = conn.execute(
                "INSERT INTO skills (name, category, description) VALUES (?, ?, ?)",
                (name, cat, desc),
            )
            skill_ids[name] = cur.lastrowid

        # 4. Companies
        comp_ids: dict[str, int] = {}
        for name, industry, desc, hq, web, tier in COMPANIES:
            cur = conn.execute(
                """
                INSERT INTO companies (name, industry, description, headquarters, website, tier, is_demo)
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (name, industry, desc, hq, web, tier),
            )
            comp_ids[name] = cur.lastrowid

        # 5. Completed Placement Drives for all 3 academic years
        drive_map: dict[tuple[str, str], int] = {}  # (company, year_label) -> drive_id
        company_depts: dict[str, list[str]] = {}
        company_role: dict[str, str] = {}
        company_pkg_range: dict[str, tuple[float, float]] = {}

        for bp in COMPANY_DRIVE_BLUEPRINTS:
            cname = bp["company"]
            company_depts[cname] = bp["depts"]
            company_role[cname] = bp["role"]
            company_pkg_range[cname] = bp["pkg"]

            for yr_label, start_y, end_y, _ in ACADEMIC_YEARS:
                # Slight realistic growth in salary packages year-over-year
                yr_factor = {"2023-24": 0.90, "2024-25": 0.96, "2025-26": 1.00}[yr_label]
                p_min = round(bp["pkg"][0] * yr_factor, 1)
                p_max = round(bp["pkg"][1] * yr_factor, 1)
                month = rng.randint(8, 11) if yr_label == "2025-26" else rng.randint(1, 5)
                drive_dt = date(start_y if month >= 8 else end_y, month, rng.randint(5, 25))
                open_dt = drive_dt - timedelta(days=21)
                deadline_dt = drive_dt - timedelta(days=7)

                cur = conn.execute(
                    """
                    INSERT INTO placement_drives (
                        company_id, academic_year_id, job_role, job_location,
                        package_min_lpa, package_max_lpa, package_disclosed, vacancies,
                        app_open_date, app_deadline, drive_date, status, selection_rounds,
                        drive_notes, is_demo
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Completed', ?, ?, 1)
                    """,
                    (
                        comp_ids[cname],
                        year_ids[yr_label],
                        bp["role"],
                        bp["location"],
                        p_min,
                        p_max,
                        bp["disclosed"],
                        bp["vacancies"],
                        open_dt.isoformat(),
                        deadline_dt.isoformat(),
                        drive_dt.isoformat(),
                        bp["rounds"],
                        "Synthetic completed drive record for DEMONSTRATION DATA.",
                    ),
                )
                d_id = cur.lastrowid
                drive_map[(cname, yr_label)] = d_id

                conn.execute(
                    """
                    INSERT INTO eligibility_criteria (
                        drive_id, eligible_departments, min_cgpa, min_tenth_pct, min_twelfth_pct,
                        max_active_backlogs, backlog_history_allowed, graduation_years,
                        required_languages, required_skills, preferred_tools, relevant_subjects,
                        official_cutoff_note, historical_cutoff_cgpa, historical_cutoff_source,
                        historical_cutoff_note, prev_shortlisted_count, prev_selected_count
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        d_id,
                        ",".join(bp["depts"]),
                        bp["min_cgpa"],
                        bp["tenth"],
                        bp["twelfth"],
                        bp["backlogs"],
                        1,
                        str(end_y),
                        bp["req_langs"],
                        bp["req_skills"],
                        bp["pref_tools"],
                        bp["subjects"],
                        bp["official_note"],
                        bp["hist_cgpa"],
                        bp["hist_src"],
                        bp["hist_note"],
                        rng.randint(14, 38),
                        rng.randint(3, bp["vacancies"]),
                    ),
                )

        # 6. Active & Upcoming Drives for 2025-26 cycle
        blueprint_by_company = {bp["company"]: bp for bp in COMPANY_DRIVE_BLUEPRINTS}
        upcoming_drive_ids: list[tuple[int, list[str]]] = []

        for cname, role, status, open_off, dl_off, drv_off, disclosed, pmin, pmax, vac in UPCOMING_DRIVE_SPECS:
            bp = blueprint_by_company[cname]
            open_dt = today + timedelta(days=open_off)
            dl_dt = today + timedelta(days=dl_off)
            drv_dt = today + timedelta(days=drv_off)
            cur = conn.execute(
                """
                INSERT INTO placement_drives (
                    company_id, academic_year_id, job_role, job_location,
                    package_min_lpa, package_max_lpa, package_disclosed, vacancies,
                    app_open_date, app_deadline, drive_date, status, selection_rounds,
                    drive_notes, is_demo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    comp_ids[cname],
                    year_ids["2025-26"],
                    role,
                    bp["location"],
                    pmin,
                    pmax,
                    1 if disclosed else 0,
                    vac,
                    open_dt.isoformat(),
                    dl_dt.isoformat(),
                    drv_dt.isoformat(),
                    status,
                    bp["rounds"],
                    "Upcoming/active demonstration recruitment drive schedule.",
                ),
            )
            d_id = cur.lastrowid
            upcoming_drive_ids.append((d_id, bp["depts"]))
            conn.execute(
                """
                INSERT INTO eligibility_criteria (
                    drive_id, eligible_departments, min_cgpa, min_tenth_pct, min_twelfth_pct,
                    max_active_backlogs, backlog_history_allowed, graduation_years,
                    required_languages, required_skills, preferred_tools, relevant_subjects,
                    official_cutoff_note, historical_cutoff_cgpa, historical_cutoff_source,
                    historical_cutoff_note, prev_shortlisted_count, prev_selected_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    d_id,
                    ",".join(bp["depts"]),
                    bp["min_cgpa"],
                    bp["tenth"],
                    bp["twelfth"],
                    bp["backlogs"],
                    1,
                    "2026",
                    bp["req_langs"],
                    bp["req_skills"],
                    bp["pref_tools"],
                    bp["subjects"],
                    bp["official_note"],
                    bp["hist_cgpa"],
                    bp["hist_src"],
                    bp["hist_note"],
                    rng.randint(12, 30),
                    rng.randint(2, vac),
                ),
            )

        # 7. Generate 192 fictional students (8 dept × 3 years × 8 students per dept-year)
        dept_short_code = {
            "CS": "CS",
            "AI & DS": "AD",
            "AI & ML": "AM",
            "ECE": "EC",
            "EEE": "EE",
            "IEM": "IM",
            "MECH": "ME",
            "CIVIL": "CV",
        }

        used_emails: set[str] = set()
        students_by_year_dept: dict[tuple[str, str], list[tuple[int, float, int, str]]] = {}

        for yr_label, start_y, end_y, _ in ACADEMIC_YEARS:
            yr_boost = {"2023-24": -0.04, "2024-25": 0.0, "2025-26": 0.03}[yr_label]
            for dept_code, _ in DEPARTMENTS:
                profile = DEPT_PROFILE[dept_code]
                eligible_companies = [c for c, ds in company_depts.items() if dept_code in ds]
                students_by_year_dept[(yr_label, dept_code)] = []

                for idx in range(1, 9):
                    fname = rng.choice(FIRST_NAMES)
                    lname = rng.choice(LAST_NAMES)
                    full_name = f"{fname} {lname}"
                    usn = f"1DT{str(start_y - 3)[2:]}{dept_short_code[dept_code]}{idx:03d}"
                    base_email = f"{fname.lower()}.{lname.lower()}.{str(end_y)[2:]}{dept_short_code[dept_code].lower()}{idx}"
                    email = f"{base_email}@demo.campusplacements.edu"
                    suffix = 1
                    while email in used_emails:
                        email = f"{base_email}_{suffix}@demo.campusplacements.edu"
                        suffix += 1
                    used_emails.add(email)

                    # Realistic placement decision
                    place_prob = max(0.45, min(0.95, profile["place_prob"] + yr_boost))
                    r = rng.random()
                    if r < place_prob:
                        status = "Placed"
                        cgpa = round(min(9.82, max(6.25, rng.gauss(8.05, 0.72))), 2)
                        backlogs = 0 if rng.random() < 0.90 else 1
                    elif r < place_prob + 0.08:
                        status = "Higher Studies"
                        cgpa = round(min(9.65, max(7.0, rng.gauss(8.1, 0.65))), 2)
                        backlogs = 0
                    else:
                        status = "Unplaced"
                        cgpa = round(min(8.6, max(5.2, rng.gauss(6.75, 0.78))), 2)
                        backlogs = rng.choices([0, 1, 2], weights=[45, 35, 20])[0]

                    tenth = round(min(98.5, max(60.0, cgpa * 9.5 + rng.uniform(-3.0, 5.0))), 1)
                    twelfth = round(min(98.0, max(58.0, cgpa * 9.3 + rng.uniform(-4.0, 5.5))), 1)
                    is_elig = 1 if (cgpa >= 6.0 and backlogs <= 1 and status != "Higher Studies") else 0

                    cur = conn.execute(
                        """
                        INSERT INTO students (
                            usn, full_name, email, department_id, academic_year_id,
                            cgpa, tenth_pct, twelfth_pct, active_backlogs,
                            is_eligible, placement_status, is_demo
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                        """,
                        (
                            usn, full_name, email, dept_ids[dept_code], year_ids[yr_label],
                            cgpa, tenth, twelfth, backlogs, is_elig, status,
                        ),
                    )
                    sid = cur.lastrowid
                    students_by_year_dept[(yr_label, dept_code)].append((sid, cgpa, backlogs, status))

                    # Assign non-uniform skill profile
                    for sk_name, prof in _pick_skills(rng, dept_code, status == "Placed"):
                        conn.execute(
                            "INSERT INTO student_skills (student_id, skill_id, proficiency_level) VALUES (?, ?, ?)",
                            (sid, skill_ids[sk_name], prof),
                        )

                    # Record offers and applications for placed students
                    if status == "Placed" and eligible_companies:
                        # Prefer higher-tier companies for higher CGPA
                        sorted_comps = sorted(
                            eligible_companies,
                            key=lambda c: abs((sum(company_pkg_range[c]) / 2.0) - (cgpa * 1.65)),
                        )
                        pool_primary = sorted_comps[: min(4, len(sorted_comps))]
                        chosen_comp = rng.choice(pool_primary)
                        pmin, pmax = company_pkg_range[chosen_comp]
                        yr_factor = {"2023-24": 0.90, "2024-25": 0.96, "2025-26": 1.00}[yr_label]
                        pkg = round(rng.uniform(pmin, pmax) * yr_factor, 2)
                        drive_id = drive_map[(chosen_comp, yr_label)]
                        offer_month = rng.randint(9, 12) if yr_label == "2025-26" else rng.randint(2, 6)
                        offer_dt = date(start_y if offer_month >= 9 else end_y, offer_month, rng.randint(1, 26))

                        conn.execute(
                            """
                            INSERT INTO applications (student_id, drive_id, applied_date, status, round_reached, notes)
                            VALUES (?, ?, ?, 'Selected', 'HR Interview', 'Synthetic demo selection')
                            """,
                            (sid, drive_id, (offer_dt - timedelta(days=15)).isoformat()),
                        )
                        conn.execute(
                            """
                            INSERT INTO offers (
                                student_id, company_id, drive_id, academic_year_id,
                                job_role, package_lpa, offer_date, offer_status, is_primary, is_demo
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Accepted', 1, 1)
                            """,
                            (
                                sid, comp_ids[chosen_comp], drive_id, year_ids[yr_label],
                                company_role[chosen_comp], pkg, offer_dt.isoformat(),
                            ),
                        )

                        # ~22% of strong placed students receive a second offer (realistic offers > placed)
                        if cgpa >= 8.0 and len(eligible_companies) >= 2 and rng.random() < 0.38:
                            alt_candidates = [c for c in eligible_companies if c != chosen_comp]
                            alt_comp = rng.choice(alt_candidates)
                            amin, amax = company_pkg_range[alt_comp]
                            alt_pkg = round(rng.uniform(amin, amax) * yr_factor, 2)
                            alt_drive = drive_map[(alt_comp, yr_label)]
                            alt_dt = offer_dt - timedelta(days=rng.randint(10, 35))
                            conn.execute(
                                """
                                INSERT OR IGNORE INTO applications (student_id, drive_id, applied_date, status, round_reached, notes)
                                VALUES (?, ?, ?, 'Selected', 'HR Interview', 'Synthetic demo alternate offer')
                                """,
                                (sid, alt_drive, (alt_dt - timedelta(days=12)).isoformat()),
                            )
                            conn.execute(
                                """
                                INSERT INTO offers (
                                    student_id, company_id, drive_id, academic_year_id,
                                    job_role, package_lpa, offer_date, offer_status, is_primary, is_demo
                                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Offered', 0, 1)
                                """,
                                (
                                    sid, comp_ids[alt_comp], alt_drive, year_ids[yr_label],
                                    company_role[alt_comp], alt_pkg, alt_dt.isoformat(),
                                ),
                            )

                    # Also seed a realistic rejected/shortlisted application for unplaced students
                    elif status == "Unplaced" and eligible_companies:
                        tried_comp = rng.choice(eligible_companies)
                        d_id = drive_map[(tried_comp, yr_label)]
                        app_status = rng.choice(["Rejected", "Interviewed", "Shortlisted"])
                        round_lbl = {
                            "Rejected": rng.choice(["Aptitude Test", "Coding Assessment", "Technical Interview"]),
                            "Interviewed": "Technical Interview",
                            "Shortlisted": "Coding Assessment",
                        }[app_status]
                        conn.execute(
                            """
                            INSERT OR IGNORE INTO applications (student_id, drive_id, applied_date, status, round_reached, notes)
                            VALUES (?, ?, ?, ?, ?, 'Synthetic demo application record')
                            """,
                            (sid, d_id, date(start_y if yr_label == "2025-26" else end_y, 9 if yr_label == "2025-26" else 3, rng.randint(2, 20)).isoformat(), app_status, round_lbl),
                        )

        # Seed some active applications for 2025-26 upcoming/active drives
        for d_id, depts in upcoming_drive_ids[:4]:
            for dept in depts:
                for sid, cgpa, backlogs, status in students_by_year_dept.get(("2025-26", dept), []):
                    if status == "Unplaced" and cgpa >= 6.5 and backlogs == 0 and rng.random() < 0.65:
                        conn.execute(
                            """
                            INSERT OR IGNORE INTO applications (student_id, drive_id, applied_date, status, round_reached, notes)
                            VALUES (?, ?, ?, 'Applied', 'Application Screening', 'Synthetic active drive application')
                            """,
                            (sid, d_id, (today - timedelta(days=rng.randint(1, 4))).isoformat()),
                        )

        # 8. Announcements
        for title, cat, content, off in ANNOUNCEMENTS:
            conn.execute(
                """
                INSERT INTO announcements (title, category, content, published_date, is_active)
                VALUES (?, ?, ?, ?, 1)
                """,
                (title, cat, content, (today + timedelta(days=off)).isoformat()),
            )

        # 9. Career guidance table
        for row in CAREER_GUIDANCE_ROWS:
            conn.execute(
                """
                INSERT INTO career_guidance (
                    department_code, target_role, industry,
                    programming_languages, technical_skills, core_subjects,
                    interview_topics, learning_areas
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                row,
            )

    return True


if __name__ == "__main__":
    created = seed_database(force=True)
    print("Seeded demonstration database successfully." if created else "Database already populated.")
