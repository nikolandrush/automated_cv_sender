import os
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Vacancy
from app.semantic_matching import match_vacancy

ids = [39, 81, 117]
db = SessionLocal()
try:
    for vacancy_id in ids:
        vacancy = db.get(Vacancy, vacancy_id)
        if vacancy is None:
            print({'vacancy_id': vacancy_id, 'status': 'NOT_FOUND'})
            continue
        result = match_vacancy(db, vacancy)
        print({'vacancy_id': vacancy_id, 'role_title': vacancy.role_title, 'status': result.get('status'), 'selected_resume_profile_id': result.get('selected_resume_profile_id'), 'ranking': result.get('ranking')})
finally:
    db.close()
