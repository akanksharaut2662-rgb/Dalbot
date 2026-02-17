from fastapi import APIRouter
import json
import os

router = APIRouter()

@router.get("/support")
def get_support_contacts():

    file_path = os.path.join("database", "support_contacts.json")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    formatted_text = ""

    for category, sections in data.items():
        formatted_text += f"\n=== {category.replace('_', ' ').title()} ===\n\n"

        for section_name, details in sections.items():
            formatted_text += f"{section_name.replace('_', ' ').title()}\n"
            formatted_text += f"{details['description']}\n"

            if details["email"]:
                formatted_text += "Email: " + ", ".join(details["email"]) + "\n"

            if details["phone"]:
                formatted_text += "Phone: " + ", ".join(details["phone"]) + "\n"

            formatted_text += "\n"

    return {"content": formatted_text}
