import re 
import pandas as pd
from docx import Document

def extract_from_docx(file_path):
    
    document = Document(file_path)
    tables = document.tables
    table = tables[0]

    # get all columns
    columns = []
    columns_table = tables[0].rows[0].cells
    for cell in columns_table:
        name = re.sub(r"\s+", " ", cell.text)
        columns.append(name)

    data = {col: [] for col in columns}


    # if cell doesnt show index column from the table
    for i, cell in enumerate(tables[0].column_cells(0)):
        if cell.text.strip() == "":
            cell.text = f"{i}"


    # for table in tables: 
    #     for iter in range(len(table.rows)):
    #         print(f"--------------ROW {iter+1}--------------------")
    #         for i, item in enumerate(table.rows[iter].cells):
    #             print(f"===={i+1}=====")
    #             print(item.text)
                

    # get all data
    for i, row in enumerate(table.rows[1:]):
        print(f"--------------ROW {i+1}--------------------")
        for j, item in enumerate(row.cells):
            print(f"====={j+1}=====")
            data[columns[j]].append(item.text)
            print(item.text)



    #into dataframe and save
    my_df = pd.DataFrame(data).set_index(f"{list(data.keys())[0]}")
    print(my_df.__class__)
    return my_df


extract_from_docx("data/3.docx")
