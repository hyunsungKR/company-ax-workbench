"""Create the local synthetic CRM database."""

from sales_followup.crm import initialize_database


if __name__ == "__main__":
    path = initialize_database()
    print(path)
