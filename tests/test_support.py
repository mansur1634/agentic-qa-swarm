from qaswarm.support import normalize_message, normalize_path, signature


def test_path_normalization():
    assert normalize_path("http://h:5077/product/42?x=1") == "/product/:id"
    assert normalize_path("/order/3f2a9b7c1d/") == "/order/:id"
    assert normalize_path("http://h") == "/"
    assert normalize_path("/a/550e8400-e29b-41d4-a716-446655440000") == "/a/:id"


def test_message_normalization_strips_numbers_ids_quotes_origin():
    a = normalize_message("HTTP 404 GET http://127.0.0.1:5077/item/12")
    b = normalize_message("HTTP 404 GET http://localhost:9999/item/99")
    assert a == b == "http get /item/"
    assert normalize_message("Cannot read 'x' of \"y\" 3") == "cannot read x of y"


def test_signature_ignores_device_and_numbers():
    s1 = signature("layout_overflow", "http://h/products", "horizontal overflow: document width 640px exceeds viewport 393px")
    s2 = signature("layout_overflow", "http://h/products", "horizontal overflow: document width 656px exceeds viewport 412px")
    assert s1 == s2
