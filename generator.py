import yaml
from pylatex import Document, Section, Subsection, Command, Package
from pylatex.utils import NoEscape
from typing import List, Dict, Optional
import os

def create_document(title: str, name: str, roll_no: str) -> Document:
    doc = Document("assignment", documentclass="article")

    doc.packages.append(Package("listings"))
    doc.packages.append(Package("fullpage"))
    doc.packages.append(Package("xcolor"))
    doc.packages.append(Package("graphicx"))

    cpp_style = r"""
\lstdefinestyle{cppstyle}{
  language=C++,
  basicstyle=\ttfamily\small,
  keywordstyle=\color{blue}\bfseries,
  commentstyle=\color{green!40!black},
  stringstyle=\color{red},
  numbers=left,
  numberstyle=\tiny\color{gray!80},
  firstnumber=1,
  stepnumber=1,
  numbersep=8pt,
  frame=single,
  rulecolor=\color{black},
  breaklines=true,
  tabsize=2,
  showstringspaces=false,
  captionpos=b
}
"""

    plainstyle = r"""
\lstdefinestyle{plainstyle}{
  basicstyle=\ttfamily\small,
  frame=single,
  rulecolor=\color{black},
  breaklines=true,
  tabsize=2,
}
"""

    doc.preamble.append(NoEscape(cpp_style))
    doc.preamble.append(NoEscape(plainstyle))

    doc.preamble.append(Command("title", NoEscape(title)))
    doc.preamble.append(Command("author", NoEscape(name)))
    doc.preamble.append(Command("date", NoEscape(roll_no)))
    doc.append(NoEscape(r"\maketitle"))
    
    return doc

def add_set(doc: Document, set_number: int, set_name: str, questions: List[Dict]):
    doc.append(NoEscape(rf"\setcounter{{subsection}}{{0}}"))
    doc.append(NoEscape(rf"\renewcommand{{\thesubsection}}{{{set_number}.\arabic{{subsection}}}}"))
    with doc.create(Section(NoEscape(set_name), numbering=False)):
        for q in questions:
            add_question(
                doc=doc,
                text=q["text"],
                code=q["code"],
                input=q.get("input"),
                output=q.get("output"),
                image_path=q.get("image"),
            )

def add_question(
    doc: Document,
    text: str,
    code: str,
    input: Optional[str] = None,
    output: Optional[str] = None,
    image_path: Optional[str] = None,
):
    with doc.create(Subsection(NoEscape(text), numbering=True)):
        
        code_block = r"\begin{lstlisting}[style=cppstyle]" + "\n" + code.strip() + "\n" + r"\end{lstlisting}"
        doc.append(NoEscape(code_block))
        
        if input:
            doc.append(NoEscape(r"\vspace{5pt}" + "\n" + r"\textbf{Input:}"))
            input_block = r"\begin{lstlisting}[style=plainstyle]" + "\n" + input.strip() + "\n" + r"\end{lstlisting}"
            doc.append(NoEscape(input_block))
        
        doc.append(NoEscape(r"\vspace{5pt}" + "\n" + r"\textbf{Output:}"))
        if output:
            output_block = r"\begin{lstlisting}[style=plainstyle]" + "\n" + output.strip() + "\n" + r"\end{lstlisting}"
            doc.append(NoEscape(output_block))

        if image_path:
            image_block = r"\vspace{2pt}" + "\n" + r"\begin{center}" + "\n" + rf"\includegraphics[width=\linewidth]{{{image_path}}}" + "\n" + r"\end{center}"
            doc.append(NoEscape(image_block))

def load_yaml_data(yaml_path: str) -> Dict:
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def generate_pdf_from_yaml(yaml_path: str, output_filename: str = "assignment_output"):
    data = load_yaml_data(yaml_path)

    doc = create_document(
        title=data["title"],
        name=data["name"],
        roll_no=data["roll_no"],
    )

    for s in data["sets"]:
        a = s['number'] if s.get('number', None) else int(s['name'][-1])
        add_set(doc, a, s["name"], s["questions"])

    doc.generate_pdf(output_filename, clean_tex=False, compiler='latex')
    print(f"PDF '{output_filename}.pdf' generated successfully!")

if __name__ == "__main__":
    yaml_file = "assignment_data.yaml"
    if not os.path.exists(yaml_file):
        print(f"YAML file '{yaml_file}' not found. Please create it first.")
    else:
        generate_pdf_from_yaml(yaml_file, "assignment")
