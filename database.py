# Import the Python standard library `os` to read system environment variables.
import os
# Import the URL-encoding tool. If your database password contains special characters such as `@`, `:`, or `#`, 
# including them directly in the connection string will cause parsing errors; 
# `quote_plus` can safely escape these characters into a URL-encoded format.
from urllib.parse import quote_plus
# Import the third-party library `python-dotenv` to read the `.env` 
# configuration file located in the project's root directory.
from dotenv import load_dotenv
# Import SQLAlchemy core functions for creating a database engine.
from sqlalchemy import create_engine
# Import the session factory generator and the ORM model base class generator.
from sqlalchemy.orm import sessionmaker, declarative_base

# Executing this function automatically locates the `.env` file in the current directory and 
# loads the key-value pairs it contains into the environment variables of the current runtime 
# (helping to avoid hardcoding credentials like usernames and passwords directly into the code).
load_dotenv()

# 
db_user = os.getenv("DB_USER")# Read the database username. Return None if not found.
db_pass = quote_plus(os.getenv("DB_PASSWORD", ""))# Read the database password (defaulting to an empty string "" if not configured) and safely escape it using `quote_plus`.
db_host = os.getenv("DB_HOST")# Read the database server address (such as localhost or a cloud server IP).
db_port = os.getenv("DB_PORT", "3306")# Read the database port number; if the environment variable is not set, use the standard MySQL port "3306" by default.
db_name = os.getenv("DB_NAME")# Read the name of the specific database to connect to.
# Prioritize attempting to read the full connection string directly from the variable named SQLALCHEMY_DATABASE_URI.
DATABASE_URL = os.getenv(
    "SQLALCHEMY_DATABASE_URI",
    # If no configuration is provided above, the second parameter is used as a default value 
    # to dynamically construct the connection string:
    # mysql+pymysql: Specifies the database type as MySQL, using `pymysql` as the underlying driver.
    f"mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}?charset=utf8mb4",
)
# • Create a database engine and manage a connection pool. 
# Setting `pool_pre_ping=True` is a crucial configuration for production environments; it sends a lightweight test request (a "ping") each time a connection is retrieved from the pool. If the connection has been dropped by MySQL (e.g., due to a timeout), it will automatically reconnect, thereby preventing the "MySQL server has gone away" error.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
# Create a database session "factory class" (note that no actual connection is established at this stage; 
# a connection session is only instantiated when `SessionLocal()` is called).
# autocommit=false: Disable auto-commit; you must manually call `db.commit()` to write data to the database, which facilitates the control of transaction rollbacks.
# Disable automatic refreshing to prevent uncommitted changes from being inadvertently synchronized to the database before a query is executed.
# bind=engine: Bind this session factory to the database engine created above.
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
# Create a base class. All data table model classes subsequently defined in `models.py` must inherit from this `Base` 
# so that SQLAlchemy can recognize and map them. (Note: In SQLAlchemy 2.0, the official recommendation is to use the new 
# syntax—`class Base(DeclarativeBase): pass`—which offers identical functionality.)
Base = declarative_base()

# FastAPI Dependencies: A database session is automatically created for each request and 
# closed automatically when the request ends.
# Define a generator function specifically for use with FastAPI's `Depends(get_db)` dependency injection.
def get_db():
    # When an HTTP request enters the interface, the session factory is invoked to create an independent database session.
    db = SessionLocal()
    # Using the `yield` keyword, the established database session is "lent" to the current interface function to perform CRUD (create, read, update, delete) operations; 
    # the code execution pauses at this point until the interface has finished processing the request and is ready to return a response.
    try:
        yield db
    # Regardless of whether the interface execution succeeds or throws an exception, the `finally` block is guaranteed to execute; 
    # it closes the current session and releases it back to the connection pool, effectively preventing database connection leaks.
    finally:
        db.close()
