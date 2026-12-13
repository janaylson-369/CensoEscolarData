import io
from datetime import datetime
from sqlalchemy import (
    create_engine, Integer, String, Text, Boolean,
    DateTime, ForeignKey, Sequence, func, text
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from enviroment import enviroment

NOME_TABELA_UF = "tb_uf"
NOME_TABELA_MUNICIPIO = "tb_municipio"
NOME_TABELA = "tb_instituicao_ensino"
NOME_TABELA_CURSO = "tb_curso_tecnico"

DB_CONFIGURACAO = {
    "host": enviroment.get("DB_HOST"),
    "port": int(enviroment.get("DB_PORT")),
    "database": enviroment.get("DB_NAME"),
    "user": enviroment.get("DB_USER"),
    "password": enviroment.get("DB_PASSWORD")
}

DATABASE_URL = (
    "postgresql+psycopg2://{user}:{password}@{host}:{port}/{database}".format(**DB_CONFIGURACAO)
)

engine = create_engine(DATABASE_URL)


class Base(DeclarativeBase):
    pass


class UFCarga(Base):
    __tablename__ = NOME_TABELA_UF

    id_seq = Sequence("tb_uf_id_seq")
    id: Mapped[int] = mapped_column(Integer, id_seq, server_default=id_seq.next_value())
    co_uf: Mapped[int] = mapped_column(Integer, primary_key=True)
    no_uf: Mapped[str] = mapped_column(String(100), nullable=False)


class MunicipioCarga(Base):
    __tablename__ = NOME_TABELA_MUNICIPIO

    id_seq = Sequence("tb_municipio_id_seq")
    id: Mapped[int] = mapped_column(Integer, id_seq, server_default=id_seq.next_value())
    co_municipio: Mapped[int] = mapped_column(Integer, primary_key=True)
    co_uf: Mapped[int] = mapped_column(Integer, ForeignKey("tb_uf.co_uf"), nullable=False)
    no_municipio: Mapped[str] = mapped_column(Text, nullable=False)


class InstituicaoEnsinoCarga(Base):
    __tablename__ = NOME_TABELA

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    co_entidade: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    nu_ano_censo: Mapped[int] = mapped_column(Integer)
    no_entidade: Mapped[str] = mapped_column(Text, nullable=False)
    co_uf: Mapped[int] = mapped_column(Integer)
    sg_uf: Mapped[str] = mapped_column(String(2))
    no_uf: Mapped[str] = mapped_column(String(255))
    co_municipio: Mapped[int] = mapped_column(Integer, ForeignKey("tb_municipio.co_municipio"), nullable=False)
    no_municipio: Mapped[str] = mapped_column(String(255))
    qt_mat_bas: Mapped[int] = mapped_column(Integer)
    qt_mat_inf: Mapped[int] = mapped_column(Integer)
    qt_mat_fund: Mapped[int] = mapped_column(Integer)
    qt_mat_med: Mapped[int] = mapped_column(Integer)
    qt_mat_prof: Mapped[int] = mapped_column(Integer)
    qt_mat_eja: Mapped[int] = mapped_column(Integer)
    qt_mat_esp: Mapped[int] = mapped_column(Integer)
    qt_matricula: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    is_internet: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    is_biblioteca: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    is_laboratorio_informatica: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    is_quadra_esportes: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    is_acessibilidade: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    is_agua_potavel: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    is_esgoto: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    ativo: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp())


class CursoTecnicoCarga(Base):
    __tablename__ = NOME_TABELA_CURSO

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    co_entidade: Mapped[int] = mapped_column(
        Integer, ForeignKey("tb_instituicao_ensino.co_entidade", ondelete="CASCADE"), nullable=False
    )
    id_area_curso_profissional: Mapped[int] = mapped_column(Integer)
    no_area_curso_profissional: Mapped[str] = mapped_column(String(255))
    co_curso_educ_profissional: Mapped[int] = mapped_column(Integer)
    no_curso_educ_profissional: Mapped[str] = mapped_column(String(255))
    ativo: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created: Mapped[datetime] = mapped_column(DateTime, server_default=func.current_timestamp())


def salvar_no_postgres(uf, municipio, instituicao, cursos, lista_colunas, lista_colunas_cursos):
    print("salvando no postgres()...")
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    conn = engine.raw_connection()
    curso = conn.cursor()
    try:
        dados_uf = io.StringIO()
        uf.to_csv(dados_uf, header=False, index=False)
        dados_uf.seek(0)
        curso.copy_expert(f"COPY {NOME_TABELA_UF} (co_uf,no_uf) FROM STDIN WITH (FORMAT CSV) ", dados_uf)

        dados_mun = io.StringIO()
        municipio.to_csv(dados_mun, header=False, index=False)
        dados_mun.seek(0)
        curso.copy_expert(f"COPY {NOME_TABELA_MUNICIPIO} (co_municipio,co_uf,no_municipio) FROM STDIN WITH (FORMAT CSV) ", dados_mun)

        dados = io.StringIO()
        instituicao.to_csv(dados, header=False, index=False)
        dados.seek(0)
        colunaDos = ','.join(lista_colunas)
        curso.copy_expert(f"COPY {NOME_TABELA} ({colunaDos}) FROM STDIN WITH (FORMAT CSV) ", dados)

        dados_cursos = io.StringIO()
        cursos.to_csv(dados_cursos, header=False, index=False)
        dados_cursos.seek(0)
        colunas_cursos_sql = ','.join(lista_colunas_cursos)
        curso.copy_expert(f"COPY {NOME_TABELA_CURSO} ({colunas_cursos_sql}) FROM STDIN WITH (FORMAT CSV) ", dados_cursos)

        conn.commit()
        print(f"\nconcluido com sucesso: {len(instituicao)} instituições e {len(cursos)} cursos migrados para postgres!!!!")
    except Exception as e:
        print(f"erro na criação da tabela: {e}")
        conn.rollback()
        conn.close()