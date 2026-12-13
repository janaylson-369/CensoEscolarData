import pandas as pd
from estrutura_da_carga import salvar_no_postgres

ARQUIVO_ESCOLA = "dados/Tabela_Escola_2025_V2.csv"
ARQUIVO_MATRICULA = "dados/Tabela_Matricula_2025_V2.csv"
ARQUIVO_CURSO = "dados/Tabela_Curso_Tecnico_2025_V2.csv"

lista_colunas = [
    "co_entidade",
    "nu_ano_censo",
    "no_entidade",
    "co_uf",
    "sg_uf",
    "no_uf",
    "co_municipio",
    "no_municipio",
    "qt_mat_bas",
    "qt_mat_inf",
    "qt_mat_fund",
    "qt_mat_med",
    "qt_mat_prof",
    "qt_mat_eja",
    "qt_mat_esp",
    "qt_matricula",
    "is_internet",
    "is_biblioteca",
    "is_laboratorio_informatica",
    "is_quadra_esportes",
    "is_acessibilidade",
    "is_agua_potavel",
    "is_esgoto",
]

lista_colunas_cursos = [
    "co_entidade",
    "id_area_curso_profissional",
    "no_area_curso_profissional",
    "co_curso_educ_profissional",
    "no_curso_educ_profissional",
]

campos_mat = [col for col in lista_colunas if col.startswith("qt_mat_")]
campos_is = [col for col in lista_colunas if col.startswith("is_")]

campos_infra_diretos = [
    "in_internet",
    "in_biblioteca",
    "in_laboratorio_informatica",
    "in_quadra_esportes",
    "in_agua_potavel",
]
campos_infra_invertidos = [
    "in_acessibilidade_inexistente",
    "in_esgoto_inexistente",
]

colunas_escolas = (
    [col for col in lista_colunas if col not in campos_mat + campos_is + ["qt_matricula"]]
    + campos_infra_diretos
    + campos_infra_invertidos
    + ["no_regiao"]
)
colunas_matriculas = ["co_entidade"] + campos_mat

campos_texto_curso = ["no_area_curso_profissional", "no_curso_educ_profissional"]
campos_int_curso = [col for col in lista_colunas_cursos if col not in campos_texto_curso]

print("lendo tabela de Escolas...")
escolas = pd.read_csv(ARQUIVO_ESCOLA, encoding="latin-1", sep=";", usecols=lambda c: c.lower() in colunas_escolas, low_memory=False).rename(columns=str.lower)

print("filtrano as regiões Nordeste e Sudeste...")
escolas = escolas[escolas["no_regiao"].str.lower().isin(["nordeste", "sudeste"])]

print("extraindo UFs e Municípios....")
uf = escolas[["co_uf", "no_uf"]].drop_duplicates(subset=["co_uf"])
municipio = escolas[["co_municipio", "co_uf", "no_municipio"]].drop_duplicates(subset=["co_municipio"])

print("tratando indicadores de infraestrutura....")
escolas["is_internet"] = escolas["in_internet"].fillna(0).astype(int)
escolas["is_biblioteca"] = escolas["in_biblioteca"].fillna(0).astype(int)
escolas["is_laboratorio_informatica"] = escolas["in_laboratorio_informatica"].fillna(0).astype(int)
escolas["is_quadra_esportes"] = escolas["in_quadra_esportes"].fillna(0).astype(int)
escolas["is_agua_potavel"] = escolas["in_agua_potavel"].fillna(0).astype(int)
escolas["is_acessibilidade"] = (escolas["in_acessibilidade_inexistente"].fillna(1) == 0).astype(int)
escolas["is_esgoto"] = (escolas["in_esgoto_inexistente"].fillna(1) == 0).astype(int)

print("lendo tabela de Matriculas....")
matriculas = pd.read_csv(ARQUIVO_MATRICULA, encoding="latin-1", sep=";", usecols=lambda c: c.lower() in colunas_matriculas, low_memory=False).rename(columns=str.lower)

print("juntando as tabelas escolas e matriculas....")
instituicao = pd.merge(escolas, matriculas, on="co_entidade")

print("colocando valores nulos com 0....")
instituicao[campos_mat] = instituicao[campos_mat].fillna(0).astype(int)
instituicao["qt_matricula"] = instituicao["qt_mat_bas"]
instituicao = instituicao[lista_colunas]

print("lendo tabela de Cursos Técnicos....")
cursos = pd.read_csv(ARQUIVO_CURSO, encoding="latin-1", sep=";", usecols=lambda c: c.lower() in lista_colunas_cursos, low_memory=False).rename(columns=str.lower)

print("filtrando cursos das instituições carregadas....")
cursos = cursos[cursos["co_entidade"].isin(instituicao["co_entidade"])][lista_colunas_cursos]

print("tratando valores nulos dos cursos....")
cursos[campos_int_curso] = cursos[campos_int_curso].fillna(0).astype(int)
cursos[campos_texto_curso] = cursos[campos_texto_curso].fillna("")

salvar_no_postgres(uf, municipio, instituicao, cursos, lista_colunas, lista_colunas_cursos)