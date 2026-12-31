import datetime

# SMART BUDGET MANAGER
# Simple monthly expense tracking console prototype (archived).
# The web application uses app.py + PostgreSQL; this file is kept as the
# original console prototype. Importing it has no side effects.


budget_list: list = []
budget_info: dict = {}


def AddExpense(Category, Item, Amount):
    current_date = datetime.datetime.now()
    return {
        "Category": Category,
        "Item": Item,
        "Amount": Amount,
        "Month": current_date.strftime("%B"),
        "Year": current_date.year,
    }


def Total_Spending():
    total: float = 0
    for i in budget_info["Expenses"]:
        total += i["Amount"]
    return total


def Check_Budget():
    total_amount: float = Total_Spending()
    if total_amount > budget_info["Total Budget"]:
        print("Danger! Budget exceeded.")
    elif total_amount >= budget_info["Total Budget"] * 0.8 and total_amount <= budget_info["Total Budget"]:
        print("Warning! Near budget limit.")
    else:
        print("Budget is under control!")


def main():
    global budget_info
    print("********WELCOME TO SMART BUDGET MANAGER********")

    name: str = str(input("Enter your name: "))
    age: int = int(input("Enter your age: "))
    total_budget: float = float(input("Enter your total budget: "))

    budget_info = {
        "Name": name,
        "Age": age,
        "Total Budget": total_budget,
        "Expenses": [],
    }
    budget_list.append(budget_info)

    while True:
        print("\n1.Add Expense")
        print("2.Show Expenses")
        print("3.Total Spending")
        print("4.Check Budget")
        print("5.Exit")

        try:
            option: int = int(input("Enter choice (1-5): "))
        except ValueError:
            print("Invalid choice!")
            continue

        if option == 1:
            category: str = str(input("Enter the category: "))
            item: str = str(input("Enter item name: "))
            try:
                amount: float = float(input(f"Enter amount of {item}: "))
            except ValueError:
                print("Invalid amount!")
                continue
            budget_info["Expenses"].append(AddExpense(category, item, amount))
        elif option == 2:
            if len(budget_info["Expenses"]) == 0:
                print("No Expense!")
            else:
                for i in budget_info["Expenses"]:
                    print("Category: ", i["Category"])
                    print("Item: ", i["Item"])
                    print("Amount: ", i["Amount"])
                    print("Month: ", i["Month"])
                    print("Year: ", i["Year"])
        elif option == 3:
            print(Total_Spending())
        elif option == 4:
            Check_Budget()
        elif option == 5:
            print("Thanks for using Smart Budget Manager!")
            break
        else:
            print("Invalid choice!")


if __name__ == "__main__":
    main()
