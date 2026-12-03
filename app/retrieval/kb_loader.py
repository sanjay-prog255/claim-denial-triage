import re
from app.config import KB_DIR


def create_slug(heading):
    heading = heading.lower().strip()
    heading = re.sub(r"[^\w\s-]", "", heading)
    return re.sub(r"\s+", "-", heading)


def split_markdown(content, source):
    sections = []

    current_heading = "Introduction"
    current_lines = []

    def save_section():
        text = "\n".join(current_lines).strip()

        if text:
            sections.append({
                "heading": current_heading,
                "content": text,
                "source": source,
                "citation": f"{source}#{create_slug(current_heading)}"
            })

    for line in content.splitlines():

        match = re.match(r"^#{1,6}\s+(.+)$", line)

        if match:
            save_section()

            current_heading = match.group(1).strip()
            current_lines = []

        else:
            current_lines.append(line)

    save_section()

    return sections


def load_kb_document(relative_path):
    path = KB_DIR / relative_path

    content = path.read_text(encoding="utf-8")

    source = f"kb/{relative_path}"

    return split_markdown(content, source)


def load_reference():
    return load_kb_document("carc_rarc_reference.md")


if __name__ == "__main__":

    sections = load_reference()

    print("Reference sections:", len(sections))

    for section in sections:
        print("Heading:", section["heading"])
        print("Citation:", section["citation"])
        print("-" * 40)


        