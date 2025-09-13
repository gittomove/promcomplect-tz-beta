import camelot
import pandas as pd
from templated.mapper import ImprovedColumnMapper


# Обновленная функция для extract_from_pdf
def extract_from_pdf(file_path):
    lattice_tables = camelot.read_pdf(file_path, pages="all", flavor="lattice", suppress_stdout=False)

    # standard template
    template_columns = [
        "№", "Наименование", "Характеристики", "Единица измерения",
        "Количество", "Место поставки", "Срок поставки", "Гарантия", "Код ОКПД-2"
    ]

    mapper = ImprovedColumnMapper(template_columns)

    # extract headers from first table
    table_columns = [cell.strip() for cell in lattice_tables[0].df.iloc[0, :].to_numpy()]
    lattice_tables[0].df = lattice_tables[0].df.iloc[1:, :]

    # ИСПОЛЬЗУЕМ BATCH МАППИНГ ВМЕСТО ОДИНОЧНОГО
    fitting_columns = mapper.map_columns_batch(table_columns)

    # prepare raw data dict
    data = {col: [] for col in table_columns}
    
    # collect data from all tables
    for i, table in enumerate(lattice_tables):
        if table.df.iloc[0, 0] == "":  
            for col_idx, col_name in enumerate(table_columns):
                data[col_name][-1] = data[col_name][-1] + "\n" + table.df.iloc[0, col_idx]
                data[col_name].extend(table.df.iloc[1:, col_idx])
        else:
            for col_idx, col_name in enumerate(table_columns):
                data[col_name].extend(table.df.iloc[:, col_idx])

    # replace first column with sequential IDs
    data[table_columns[0]] = [i for i in range(1, len(data[table_columns[0]]) + 1)]

    num_rows = len(next(iter(data.values()))) if data else 0
    
    # build final dict with template columns
    result_data = {col: [] for col in template_columns}
    
    # ОБРАЩАЕМ СЛОВАРЬ fitting_columns для использования
    template_to_source = {v: k for k, v in fitting_columns.items()}
    
    for template_col in template_columns:
        if template_col in template_to_source:
            source_col = template_to_source[template_col]
            if source_col in data:
                result_data[template_col].extend(data[source_col])
        
        # Fill missing columns with empty strings to match the length
        if len(result_data[template_col]) == 0:
            result_data[template_col] = [""] * num_rows
        elif len(result_data[template_col]) != num_rows:
            result_data[template_col].extend([""] * (num_rows - len(result_data[template_col])))

    print("\nColumn mapping:")
    for source_col, template_col in fitting_columns.items():
        print(f"  {template_col} ← {source_col}")
    
    print("\nUnmapped template columns:")
    mapped_template_cols = set(fitting_columns.values())
    unmapped = [col for col in template_columns if col not in mapped_template_cols]
    for col in unmapped:
        print(f"  {col}")
    
    print(f"\nDataFrame with {num_rows} rows:")
    print(pd.DataFrame(result_data))
    
    return result_data

print(extract_from_pdf("data/4.pdf"))
