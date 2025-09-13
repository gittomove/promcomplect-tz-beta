import camelot
import pandas as pd

def extract_from_pdf(file_path) -> pd.DataFrame:
    lattice_tables = camelot.read_pdf(file_path, pages="all", flavor="lattice", suppress_stdout=False)

    columns = ["Name", "Description", "counting name", "amount", "date", "place", "guarant info", "code"]
    lattice_tables[0].df = lattice_tables[0].df.iloc[1:, :]

    data = {col: [] for col in columns}

    for i, table in enumerate(lattice_tables):
        print(table.df.iloc[:, 1])

        if table.df.iloc[0, 0] == "":
            # если певая ячейка пустая, то нужно дописать первую строку к предыдущей
            for col_idx, col_name in enumerate(columns):
                # прибавляем текст к последнему элементу
                data[col_name][-1] = data[col_name][-1] + "\n" + table.df.iloc[0, col_idx+1]
                # добавляем остальные строки (начиная со второй)
                data[col_name].extend(table.df.iloc[1:, col_idx+1])
        else:
            # просто добавляем все строки таблицы
            for col_idx, col_name in enumerate(columns):
                data[col_name].extend(table.df.iloc[:, col_idx+1])


    result_table = pd.DataFrame(data)
    # result_table["№ п/п"] = [num for num in range(1, len(result_table)+1)]
    # result_table.set_index("№ п/п")
    # result_table.set_index("№ п/п")
    return data


extract_from_pdf("data/4.pdf")


