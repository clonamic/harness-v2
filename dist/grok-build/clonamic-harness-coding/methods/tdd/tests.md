# 좋은 테스트와 나쁜 테스트

## 좋은 테스트

Through the public interface. Call the module the way its callers do and let its real internal parts run, with no mocks of them. This is about where the test enters, not how much it starts up: one function call can be such a test. A test that needs infrastructure the suite does not have is a cost question, and `methods/tdd.md` answers it.

```python
# GOOD: observable behavior
def test_user_can_check_out_with_valid_cart():
    cart = create_cart()
    cart.add(product)
    result = checkout(cart, payment_method)
    assert result.status == "confirmed"
```

- It tests behavior that users or callers care about.
- It uses the public API only.
- It survives an internal refactor.
- It describes what, not how.
- It makes one logical assertion.

## 나쁜 테스트

**Implementation-detail tests** are coupled to internal structure.

```python
# BAD: asserts an internal call
def test_checkout_calls_payment_service():
    with patch("shop.payment_service.process") as process:
        checkout(cart, payment)
    process.assert_called_with(cart.total)
```

Red flags:

- mocking internal collaborators;
- testing private methods;
- asserting on call counts or call order;
- breaking on a refactor that changed no behavior;
- a test name that describes how, not what;
- verifying by going around the interface.

```python
# BAD: goes around the interface to verify
def test_create_user_saves_to_database():
    create_user(name="Alice")
    row = db.query("SELECT * FROM users WHERE name = ?", ["Alice"])
    assert row is not None


# GOOD: verifies through the interface
def test_created_user_can_be_retrieved():
    user = create_user(name="Alice")
    assert get_user(user.id).name == "Alice"
```

**Tautological tests** restate the implementation in the expected value, so they pass by construction.

```python
# BAD: the expected value is computed the way the code computes it
def test_calculate_total_sums_line_items():
    items = [{"price": 10}, {"price": 5}]
    expected = sum(item["price"] for item in items)
    assert calculate_total(items) == expected


# GOOD: the expected value is an independent, known literal
def test_calculate_total_sums_line_items():
    assert calculate_total([{"price": 10}, {"price": 5}]) == 15
```
