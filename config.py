import pyodbc

SERVER = r'localhost'
DATABASE = 'libshop'

def get_db_connection():
  conn_str = (
      'DRIVER={ODBC Driver 17 for SQL Server};'
      f'SERVER={SERVER};'
      f'DATABASE={DATABASE};'
      'Trusted_Connection=yes;'
      'TrustServerCertificate=yes;'
  )
  return pyodbc.connect(conn_str)
