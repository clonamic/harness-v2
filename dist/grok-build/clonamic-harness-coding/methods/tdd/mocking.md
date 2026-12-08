# 모의 객체를 쓸 때

Mock at system boundaries only:

- external APIs (payment, email);
- databases, sometimes. Prefer a test database;
- time and randomness;
- the file system, sometimes.

Do not mock your own classes and modules, internal collaborators, or anything else you control.

## 모의하기 쉬운 경계

At a system boundary, design the interface so that it is easy to mock.

**Pass dependencies in.** Do not create them inside.

```python
# Easy to mock
def process_payment(order, payment_client):
    return payment_client.charge(order.total)


# Hard to mock
def process_payment(order):
    client = StripeClient(os.environ["STRIPE_KEY"])
    return client.charge(order.total)
```

**Prefer one function per external operation over a generic fetcher.**

```python
# GOOD: each function is mocked on its own
class Api:
    def get_user(self, user_id):
        return self._get(f"/users/{user_id}")

    def get_orders(self, user_id):
        return self._get(f"/users/{user_id}/orders")

    def create_order(self, data):
        return self._post("/orders", data)


# BAD: the mock needs conditional logic inside
class Api:
    def fetch(self, endpoint, **options):
        return self._request(endpoint, **options)
```

With one function per operation, each mock returns one shape, test setup has no conditional logic, a test shows which endpoints it exercises, and each endpoint keeps its own types.
