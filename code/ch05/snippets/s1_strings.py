customer = "Nabadiganta University"
count = 3

print("Customer: " + customer)
print(f"{customer} sent {count} notices")
print("-" * 20)

prompt = f"""Summarize the notice for {customer}.
Use at most {count} sentences."""
print(prompt)
