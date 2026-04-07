let cart = JSON.parse(localStorage.getItem("foodiehub_cart")) || [];
let currentCategory = "All";

function saveCart() {
  localStorage.setItem("foodiehub_cart", JSON.stringify(cart));
}

function escapeQuotes(text) {
  return text.replace(/'/g, "\\'");
}

async function loadCurrentUser() {
  const response = await fetch("/api/current-user");
  const result = await response.json();

  const userInfo = document.getElementById("userInfo");
  if (!userInfo) return;

  if (result.logged_in) {
    userInfo.innerHTML = `
      <p>Welcome, <strong>${result.user.name}</strong> (${result.user.role})
      <button onclick="logoutUser()" class="small-btn">Logout</button></p>
    `;
  } else {
    userInfo.innerHTML = `
      <p><a href="/login">Login</a> or <a href="/signup">Signup</a></p>
    `;
  }
}

async function logoutUser() {
  await fetch("/api/logout");
  alert("Logged out successfully");
  window.location.reload();
}

async function loadProducts(category = "All", search = "") {
  currentCategory = category;

  const response = await fetch(`/api/products?category=${encodeURIComponent(category)}&search=${encodeURIComponent(search)}`);
  const products = await response.json();

  const grid = document.getElementById("productGrid");
  grid.innerHTML = "";

  if (!products.length) {
    grid.innerHTML = "<p class='empty-msg'>No products found.</p>";
    return;
  }

  products.forEach(product => {
    grid.innerHTML += `
      <div class="product-card">
        <img src="${product.image}" alt="${product.name}" onerror="this.src='https://via.placeholder.com/250'">
        <h3>${product.name}</h3>
        <p>${product.description || ""}</p>
        <p class="price">₹${product.price}</p>
        <p class="vendor-name">Vendor: ${product.vendor_name}</p>
        <button onclick="addToCart(${product.id}, '${escapeQuotes(product.name)}', ${product.price})">Add to Cart</button>
      </div>
    `;
  });
}

function searchProducts() {
  const search = document.getElementById("searchInput").value.trim();
  loadProducts(currentCategory, search);
}

function filterCategory(category, event) {
  document.querySelectorAll(".filter-btn").forEach(btn => btn.classList.remove("active"));
  event.target.classList.add("active");

  const search = document.getElementById("searchInput").value.trim();
  loadProducts(category, search);
}

function addToCart(productId, name, price) {
  const existing = cart.find(item => item.product_id === productId);

  if (existing) {
    existing.quantity += 1;
  } else {
    cart.push({
      product_id: productId,
      name,
      price,
      quantity: 1
    });
  }

  saveCart();
  renderCart();
}

function increaseQty(index) {
  cart[index].quantity += 1;
  saveCart();
  renderCart();
}

function decreaseQty(index) {
  if (cart[index].quantity > 1) {
    cart[index].quantity -= 1;
  } else {
    cart.splice(index, 1);
  }
  saveCart();
  renderCart();
}

function removeItem(index) {
  cart.splice(index, 1);
  saveCart();
  renderCart();
}

function renderCart() {
  const cartItems = document.getElementById("cartItems");
  const cartCount = document.getElementById("cartCount");
  const cartTotal = document.getElementById("cartTotal");

  if (!cartItems || !cartCount || !cartTotal) return;

  cartItems.innerHTML = "";

  let total = 0;
  let count = 0;

  if (cart.length === 0) {
    cartItems.innerHTML = "<p class='empty-msg'>Your cart is empty.</p>";
  }

  cart.forEach((item, index) => {
    total += item.price * item.quantity;
    count += item.quantity;

    cartItems.innerHTML += `
      <div class="cart-item">
        <div>
          <h4>${item.name}</h4>
          <p>₹${item.price} x ${item.quantity}</p>
        </div>
        <div class="cart-actions">
          <button onclick="increaseQty(${index})">+</button>
          <button onclick="decreaseQty(${index})">-</button>
          <button onclick="removeItem(${index})">Remove</button>
        </div>
      </div>
    `;
  });

  cartCount.textContent = count;
  cartTotal.textContent = `Total: ₹${total}`;
}

async function placeOrder() {
  const customerName = document.getElementById("customerName").value.trim();
  const customerPhone = document.getElementById("customerPhone").value.trim();
  const customerAddress = document.getElementById("customerAddress").value.trim();

  if (!customerName || !customerPhone || !customerAddress) {
    alert("Please fill all customer details");
    return;
  }

  if (cart.length === 0) {
    alert("Your cart is empty");
    return;
  }

  const response = await fetch("/api/place-order", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      customerName,
      customerPhone,
      customerAddress,
      items: cart.map(item => ({
        product_id: item.product_id,
        quantity: item.quantity
      }))
    })
  });

  const result = await response.json();

  if (result.success) {
    alert(`Order placed successfully! Order ID: ${result.order_id}`);
    cart = [];
    saveCart();
    renderCart();

    document.getElementById("customerName").value = "";
    document.getElementById("customerPhone").value = "";
    document.getElementById("customerAddress").value = "";
  } else {
    alert(result.message);
  }
}

window.onload = function () {
  loadCurrentUser();
  loadProducts();
  renderCart();
};