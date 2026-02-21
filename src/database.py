import duckdb
import pandas as pd
from pathlib import Path

class AnalyticsDB:
    def __init__(self, data_dir: str = "data"):
        # Initialize an in-memory database
        self.con = duckdb.connect(database=':memory:')
        self.data_path = Path(data_dir)
        self._load_data()

    def _load_data(self):
        """Register CSV files as SQL tables using literal CSV column headers."""
        datasets = ['group_queues', 'estate', 'agents']
        
        for ds in datasets:
            file_path = self.data_path / f"{ds}.csv"
            if not file_path.exists():
                continue

            if ds == 'group_queues':
                # Literal Header: "Interval (MS Excel Serial Value)"
                self.con.execute(f"""
                    CREATE TABLE {ds} AS 
                    SELECT 
                        CAST('1899-12-30' AS TIMESTAMP) + 
                        to_seconds(CAST("Interval (MS Excel Serial Value)" * 86400 AS BIGINT)) as timestamp,
                        * EXCLUDE ("Interval (MS Excel Serial Value)")
                    FROM read_csv_auto('{file_path}')
                """)
                print(f"✅ Loaded {ds} via Excel Serial column.")
            
            else:
                # Literal Header: "Interval" (The string format)
                self.con.execute(f"""
                    CREATE TABLE {ds} AS 
                    SELECT 
                        strptime(
                            regexp_extract("Interval", '(\\d{{2}}/\\d{{2}}/\\d{{4}})') || ' ' || 
                            regexp_extract("Interval", '(\\d{{2}}:\\d{{2}}:\\d{{2}})'), 
                            '%d/%m/%Y %H:%M:%S'
                        ) as timestamp,
                        * EXCLUDE ("Interval")
                    FROM read_csv_auto('{file_path}')
                """)
                print(f"✅ Loaded {ds} via String Interval column.")
        
    # def _load_data(self):
    #     """Register CSV files as SQL tables."""
    #     datasets = ['group_queues', 'estate', 'agents']
    #     for ds in datasets:
    #         file_path = self.data_path / f"{ds}.csv"
    #         print(file_path)
    #         if file_path.exists():
    #             print(f"Generating {ds} table")
    #             self.con.execute(f"""
    #                 CREATE TABLE {ds} AS 
    #                 SELECT * FROM read_csv_auto('{file_path}')
    #             """)
    #             # Ensure the timestamp column is actually a TIMESTAMP type
    #             # self.con.execute(f"ALTER TABLE {ds} ALTER timestamp TYPE TIMESTAMP")
    #         else:
    #             print(f"Warning: {file_path} not found.")

    def query(self, sql: str) -> pd.DataFrame:
        """Execute a query and return a Pandas DataFrame."""
        return self.con.execute(sql).df()

    def get_schema(self) -> str:
        """Returns the schema to feed into the LLM prompt."""
        return self.con.execute("PRAGMA show_tables_expanded").df().to_string()