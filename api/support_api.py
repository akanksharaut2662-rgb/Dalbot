from fastapi import APIRouter
import json
import os

router = APIRouter()

@router.get("/support")
def get_support_contacts():

    file_path = os.path.join("database", "support_contacts.json")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    lines = []

    lines.append("🎓 DALHOUSIE SUPPORT DIRECTORY")
    lines.append("=" * 40)
    lines.append("")

    for category, sections in data.items():
        lines.append(f"📌 {category.replace('_', ' ').title()}")
        lines.append("-" * 40)
        lines.append("")

        for section_name, details in sections.items():
            lines.append(f"🔹 {section_name.replace('_', ' ').title()}")
            lines.append(f"{details['description']}")
            
            if details["email"]:
                lines.append(f"   📧 Email: {', '.join(details['email'])}")

            if details["phone"]:
                lines.append(f"   📞 Phone: {', '.join(details['phone'])}")

            lines.append("")  # blank line between sections

        lines.append("")  # blank line between categories

    formatted_text = "\n".join(lines)

    return {"content": formatted_text}
