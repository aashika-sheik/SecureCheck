import sqlite3
import pandas as pd

# Function to run any SQL query and return a Pandas DataFrame
def run_query(sql: str, db_path: str = "../traffic_stops.db") -> pd.DataFrame:
    """
    Execute a SQL query on the SQLite database and return results as a DataFrame.
    
    Parameters:
    - sql (str): SQL query string
    - db_path (str): Path to the SQLite database file
    
    Returns:
    - pd.DataFrame: Query result
    """
    try:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql_query(sql, conn)
        conn.close()
        return df
    except Exception as e:
        print(f"Error executing query: {e}")
        return pd.DataFrame()  # Return empty DataFrame on error
