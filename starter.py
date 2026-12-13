forecast_income, forecast_expense = 10, 4
actual_income, actual_expense = 9, 3
income_error = actual_income - forecast_income
expense_error = actual_expense - forecast_expense
net_error = income_error - expense_error
assert (income_error, expense_error, net_error) == (-1, -1, 0)
print(f"Actual minus forecast (millions): income {income_error}, expense {expense_error}, NII {net_error}")
