import os
import pandas as pd
from datetime import datetime

from templated.pdf_to_tempalte import extract_from_pdf
from templated.docx_to_template import extract_from_docx

files = os.listdir("data")
all_data = []

for file in files:
    file_path = f"data/{file}"
    
    if file.find(".docx") != -1:
        print(f"{file} is a Word Document")
        data = extract_from_docx(file_path)
        all_data.append(data)
        
    elif file.find(".pdf") != -1: 
        print(f"{file} is a PDF format file")
        data = extract_from_pdf(file_path)
        all_data.append(data)

# собираем количества и единицы
quantities = []
units = []

for data in all_data:
    if "Количество" in data and "Единица измерения" in data:
        for qty, unit in zip(data["Количество"], data["Единица измерения"]):
            if qty.strip():
                quantities.append(qty.strip())
                units.append(unit.strip())

# создаем финальный DataFrame
result_data = {
    '№': list(range(1, len(quantities) + 1)),
    'Количество': quantities,
    'Единица измерения': units
}

df = pd.DataFrame(result_data)

# сохраняем
now = datetime.now()
filename = f"tovar-count-{now.strftime('%Y-%m-%d_%H-%M-%S')}.xlsx"

with pd.ExcelWriter(filename, engine='openpyxl') as writer:
    df.to_excel(writer, index=False, sheet_name='Количество')
    worksheet = writer.sheets['Количество']
    for cell in worksheet[1]:
        cell.font = cell.font.copy(bold=True)

print(f"Файл сохранен: {filename}")
print(f"Всего записей: {len(quantities)}")