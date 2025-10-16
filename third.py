import streamlit as st
import csv
import os
import pandas as pd
from datetime import datetime
from io import StringIO
import time

# Page configuration
st.set_page_config(
    page_title="GST Management System",
    page_icon="📊",
    layout="wide"
)

# Simple CSS for better look
st.markdown("""
    <style>
    .stMetric {
        background-color: white;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

class GSTManagementSystem:
    def __init__(self, csv_file='gst_products.csv'):
        self.csv_file = csv_file
        self.products = []
        self.load_products()
    
    def sanitize_csv_value(self, value):
        """Sanitize CSV values to prevent formula injection"""
        value_str = str(value)
        if value_str.startswith(('=', '+', '-', '@', '\t', '')):
            return "'" + value_str
        return value_str
    
    def load_products(self):
        """Load products from CSV file"""
        if os.path.exists(self.csv_file):
            with open(self.csv_file, 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                self.products = [row for row in reader]
        else:
            self.products = [
                {'Product': 'Rice', 'Category': 'Food Grains', 'GST_Rate': '5'},
                {'Product': 'Laptop', 'Category': 'Electronics', 'GST_Rate': '18'},
                {'Product': 'Mobile Phone', 'Category': 'Electronics', 'GST_Rate': '18'},
                {'Product': 'Clothing', 'Category': 'Textile', 'GST_Rate': '12'},
                {'Product': 'Luxury Car', 'Category': 'Automobile', 'GST_Rate': '28'},
                {'Product': 'Medicines', 'Category': 'Healthcare', 'GST_Rate': '12'},
                {'Product': 'Books', 'Category': 'Education', 'GST_Rate': '0'},
            ]
            self.save_products()
    
    def save_products(self):
        """Save products to CSV file"""
        with open(self.csv_file, 'w', newline='', encoding='utf-8') as file:
            fieldnames = ['Product', 'Category', 'GST_Rate']
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for product in self.products:
                sanitized_product = {
                    k: self.sanitize_csv_value(v) for k, v in product.items()
                }
                writer.writerow(sanitized_product)
    
    def add_product(self, product_name, category, gst_rate):
        """Add a new product with validation"""
        valid_rates = [0, 5, 12, 18, 28]
        if gst_rate not in valid_rates:
            return False, f"Invalid GST rate. Must be one of {valid_rates}"
        
        if not product_name.strip():
            return False, "Product name cannot be empty"
        
        self.products.append({
            'Product': product_name.strip(),
            'Category': category.strip(),
            'GST_Rate': str(gst_rate)
        })
        self.save_products()
        return True, f"Added product: {product_name}"
    
    def get_products_df(self):
        """Return products as pandas DataFrame"""
        return pd.DataFrame(self.products)
    
    def calculate_gst(self, product_name, base_amount, quantity, 
                     transaction_type, from_state, to_state):
        """Calculate GST based on transaction type"""
        product = next((p for p in self.products 
                       if p['Product'].lower() == product_name.lower()), None)
        
        if not product:
            return None
        
        gst_rate = float(product['GST_Rate'])
        total_base = base_amount * quantity
        gst_amount = (total_base * gst_rate) / 100
        
        result = {
            'product': product['Product'],
            'category': product['Category'],
            'base_amount': base_amount,
            'quantity': quantity,
            'subtotal': total_base,
            'gst_rate': gst_rate,
            'gst_amount': gst_amount,
            'total': total_base + gst_amount,
            'transaction_type': transaction_type,
            'from_state': from_state,
            'to_state': to_state
        }
        
        if transaction_type == 'Intra-State':
            result['cgst'] = gst_amount / 2
            result['sgst'] = gst_amount / 2
            result['cgst_rate'] = gst_rate / 2
            result['sgst_rate'] = gst_rate / 2
        else:
            result['igst'] = gst_amount
            result['igst_rate'] = gst_rate
        
        return result

# Initialize session state
if 'gst_system' not in st.session_state:
    st.session_state.gst_system = GSTManagementSystem()

if 'invoice_items' not in st.session_state:
    st.session_state.invoice_items = []

# Main app
st.title("📊 GST Management System")
st.markdown("---")

# Sidebar navigation
menu = st.sidebar.selectbox(
    "Menu",
    ["🏠 Home", "📦 Products", "➕ Add Product", "🧮 GST Calculator", 
     "📊 State Comparison", "📄 Generate Invoice"]
)

# HOME PAGE
if menu == "🏠 Home":
    st.header("Welcome to GST Management System")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Products", len(st.session_state.gst_system.products))
    
    with col2:
        categories = set(p['Category'] for p in st.session_state.gst_system.products)
        st.metric("Categories", len(categories))
    
    with col3:
        st.metric("Invoice Items", len(st.session_state.invoice_items))
    
    st.info("👈 Use the sidebar to navigate through different features")
    
    st.subheader("GST Rate Structure in India")
    rate_info = pd.DataFrame({
        'GST Rate': ['0%', '5%', '12%', '18%', '28%'],
        'Examples': [
            'Books, Newspapers, Education',
            'Food Grains, Sugar, Tea, Coffee',
            'Medicines, Computers, Processed Food',
            'Electronics, Soap, Toothpaste, Capital Goods',
            'Luxury Cars, Tobacco, Aerated Drinks'
        ]
    })
    st.table(rate_info)

# PRODUCTS PAGE
elif menu == "📦 Products":
    st.header("Product List")
    
    if st.session_state.gst_system.products:
        df = st.session_state.gst_system.get_products_df()
        df['GST_Rate'] = df['GST_Rate'] + '%'
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        # Download option
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download Products CSV",
            data=csv,
            file_name="gst_products.csv",
            mime="text/csv"
        )
    else:
        st.warning("No products found")

# ADD PRODUCT PAGE
elif menu == "➕ Add Product":
    st.header("Add New Product")
    
    with st.form("add_product_form"):
        product_name = st.text_input("Product Name *")
        category = st.text_input("Category *")
        gst_rate = st.selectbox("GST Rate *", [0, 5, 12, 18, 28])
        
        submitted = st.form_submit_button("Add Product")
        
        if submitted:
            if product_name and category:
                success, message = st.session_state.gst_system.add_product(
                    product_name, category, gst_rate
                )
                if success:
                    st.success(f"✅ {message}")
                    st.balloons()
                    time.sleep(0.8)
                    st.rerun()
                else:
                    st.error(message)
            else:
                st.error("Please fill all required fields")

# GST CALCULATOR PAGE
elif menu == "🧮 GST Calculator":
    st.header("GST Calculator")
    
    if not st.session_state.gst_system.products:
        st.warning("Please add products first")
    else:
        col1, col2 = st.columns(2)
        
        with col1:
            product_names = [p['Product'] for p in st.session_state.gst_system.products]
            selected_product = st.selectbox("Select Product", product_names)
            base_amount = st.number_input("Base Amount (₹)", min_value=0.0, value=1000.0)
            quantity = st.number_input("Quantity", min_value=1, value=1)
        
        with col2:
            transaction_type = st.radio("Transaction Type", 
                                       ["Intra-State", "Inter-State"])
            from_state = st.text_input("From State", "Maharashtra")
            
            if transaction_type == "Inter-State":
                to_state = st.text_input("To State", "Gujarat")
            else:
                to_state = from_state
        
        if st.button("Calculate GST", type="primary"):
            with st.spinner("Calculating GST..."):
                time.sleep(0.5)
                result = st.session_state.gst_system.calculate_gst(
                    selected_product, base_amount, quantity, 
                    transaction_type, from_state, to_state
                )
            
            if result:
                st.success("✅ Calculation Complete!")
                
                # Display results
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Subtotal", f"₹{result['subtotal']:,.2f}")
                with col2:
                    st.metric("GST Amount", f"₹{result['gst_amount']:,.2f}")
                with col3:
                    st.metric("Total Amount", f"₹{result['total']:,.2f}")
                
                # Tax breakdown
                st.subheader("Tax Breakdown")
                
                if transaction_type == "Intra-State":
                    breakdown_df = pd.DataFrame({
                        'Tax Component': ['CGST', 'SGST', 'Total GST'],
                        'Rate': [f"{result['cgst_rate']}%", f"{result['sgst_rate']}%", 
                                f"{result['gst_rate']}%"],
                        'Amount': [f"₹{result['cgst']:,.2f}", f"₹{result['sgst']:,.2f}", 
                                  f"₹{result['gst_amount']:,.2f}"]
                    })
                else:
                    breakdown_df = pd.DataFrame({
                        'Tax Component': ['IGST', 'Total GST'],
                        'Rate': [f"{result['igst_rate']}%", f"{result['gst_rate']}%"],
                        'Amount': [f"₹{result['igst']:,.2f}", f"₹{result['gst_amount']:,.2f}"]
                    })
                
                st.table(breakdown_df)

# STATE COMPARISON PAGE
elif menu == "📊 State Comparison":
    st.header("GST Comparison Between States")
    
    if not st.session_state.gst_system.products:
        st.warning("Please add products first")
    else:
        product_names = [p['Product'] for p in st.session_state.gst_system.products]
        
        col1, col2 = st.columns(2)
        with col1:
            selected_product = st.selectbox("Select Product", product_names)
            base_amount = st.number_input("Base Amount (₹)", min_value=0.0, value=10000.0)
        
        with col2:
            state1 = st.text_input("State 1", "Maharashtra")
            state2 = st.text_input("State 2", "Karnataka")
        
        if st.button("Compare", type="primary"):
            with st.spinner("Comparing states..."):
                time.sleep(0.5)
                product = next(p for p in st.session_state.gst_system.products 
                              if p['Product'] == selected_product)
                gst_rate = float(product['GST_Rate'])
                gst_amount = (base_amount * gst_rate) / 100
            
            st.success("✅ Comparison Complete!")
            
            st.subheader(f"Comparison for {selected_product}")
            st.info(f"GST Rate: {gst_rate}% | Base Amount: ₹{base_amount:,.2f}")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.markdown(f"### {state1} (Intra-State)")
                st.write(f"CGST ({gst_rate/2}%): ₹{gst_amount/2:,.2f}")
                st.write(f"SGST ({gst_rate/2}%): ₹{gst_amount/2:,.2f}")
                st.write(f"*Total: ₹{base_amount + gst_amount:,.2f}*")
            
            with col2:
                st.markdown(f"### {state2} (Intra-State)")
                st.write(f"CGST ({gst_rate/2}%): ₹{gst_amount/2:,.2f}")
                st.write(f"SGST ({gst_rate/2}%): ₹{gst_amount/2:,.2f}")
                st.write(f"*Total: ₹{base_amount + gst_amount:,.2f}*")
            
            with col3:
                st.markdown(f"### {state1} → {state2}")
                st.markdown("(Inter-State)")
                st.write(f"IGST ({gst_rate}%): ₹{gst_amount:,.2f}")
                st.write(f"*Total: ₹{base_amount + gst_amount:,.2f}*")
            
            st.info("💡 GST rates are uniform across India. The difference is only in tax distribution: CGST+SGST (intra-state) vs IGST (inter-state)")

# GENERATE INVOICE PAGE
elif menu == "📄 Generate Invoice":
    st.header("Generate Invoice")
    
    tab1, tab2, tab3 = st.tabs(["📝 Invoice Details", "➕ Add Items", "📄 Preview & Generate"])
    
    with tab1:
        st.subheader("Company Details")
        col1, col2 = st.columns(2)
        with col1:
            company_name = st.text_input("Company Name", "Your Company Pvt Ltd")
            company_address = st.text_area("Company Address", "123, Business Street, Mumbai")
        with col2:
            company_gstin = st.text_input("Company GSTIN", "27XXXXX1234X1ZX")
            invoice_no = st.text_input("Invoice Number", f"INV-{datetime.now().strftime('%Y%m%d')}")
        
        st.subheader("Customer Details")
        col1, col2 = st.columns(2)
        with col1:
            customer_name = st.text_input("Customer Name", "ABC Corporation")
            customer_address = st.text_area("Customer Address", "456, Market Road, Delhi")
        with col2:
            customer_gstin = st.text_input("Customer GSTIN", "07XXXXX5678X1ZY")
    
    with tab2:
        st.subheader("Add Items to Invoice")
        
        if st.session_state.gst_system.products:
            with st.form("add_invoice_item"):
                product_names = [p['Product'] for p in st.session_state.gst_system.products]
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    item_product = st.selectbox("Product", product_names)
                with col2:
                    item_quantity = st.number_input("Quantity", min_value=1, value=1)
                with col3:
                    item_rate = st.number_input("Rate (₹)", min_value=0.0, value=100.0)
                
                item_transaction = st.radio("Transaction Type", 
                                           ["Intra-State", "Inter-State"])
                
                add_item = st.form_submit_button("Add to Invoice")
                
                if add_item:
                    product = next(p for p in st.session_state.gst_system.products 
                                  if p['Product'] == item_product)
                    gst_rate = float(product['GST_Rate'])
                    amount = item_quantity * item_rate
                    gst_amount = (amount * gst_rate) / 100
                    
                    st.session_state.invoice_items.append({
                        'Product': item_product,
                        'Category': product['Category'],
                        'Quantity': item_quantity,
                        'Rate': item_rate,
                        'Amount': amount,
                        'GST Rate': gst_rate,
                        'GST Amount': gst_amount,
                        'Total': amount + gst_amount,
                        'Transaction': item_transaction
                    })
                    st.success(f"✅ Added {item_product} to invoice!")
                    time.sleep(0.5)
                    st.rerun()
        
        if st.session_state.invoice_items:
            st.subheader("Current Items")
            items_df = pd.DataFrame(st.session_state.invoice_items)
            st.dataframe(items_df, use_container_width=True)
            
            if st.button("Clear All Items"):
                st.session_state.invoice_items = []
                st.rerun()
    
    with tab3:
        if not st.session_state.invoice_items:
            st.warning("Please add items to the invoice first")
        else:
            st.subheader("Invoice Preview")
            
            # Calculate totals
            subtotal = sum(item['Amount'] for item in st.session_state.invoice_items)
            total_gst = sum(item['GST Amount'] for item in st.session_state.invoice_items)
            grand_total = subtotal + total_gst
            
            # Display invoice
            st.markdown(f"### Tax Invoice")
            st.markdown(f"*Invoice No:* {invoice_no} | *Date:* {datetime.now().strftime('%Y-%m-%d')}")
            
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("*From:*")
                st.write(company_name)
                st.write(company_address)
                st.write(f"GSTIN: {company_gstin}")
            
            with col2:
                st.markdown("*Bill To:*")
                st.write(customer_name)
                st.write(customer_address)
                st.write(f"GSTIN: {customer_gstin}")
            
            st.markdown("---")
            
            # Items table
            invoice_display = pd.DataFrame(st.session_state.invoice_items)
            invoice_display['Rate'] = invoice_display['Rate'].apply(lambda x: f"₹{x:,.2f}")
            invoice_display['Amount'] = invoice_display['Amount'].apply(lambda x: f"₹{x:,.2f}")
            invoice_display['GST Rate'] = invoice_display['GST Rate'].apply(lambda x: f"{x}%")
            invoice_display['GST Amount'] = invoice_display['GST Amount'].apply(lambda x: f"₹{x:,.2f}")
            invoice_display['Total'] = invoice_display['Total'].apply(lambda x: f"₹{x:,.2f}")
            
            st.dataframe(invoice_display, use_container_width=True)
            
            # Summary
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Subtotal", f"₹{subtotal:,.2f}")
            with col2:
                st.metric("Total GST", f"₹{total_gst:,.2f}")
            with col3:
                st.metric("Grand Total", f"₹{grand_total:,.2f}")
            
            if st.button("Generate & Download Invoice", type="primary"):
                with st.spinner("Generating invoice..."):
                    time.sleep(0.5)
                    # Create invoice text
                    invoice_text = f"""
TAX INVOICE
{'='*80}

Invoice No: {invoice_no}
Date: {datetime.now().strftime('%Y-%m-%d')}

FROM:
{company_name}
{company_address}
GSTIN: {company_gstin}

BILL TO:
{customer_name}
{customer_address}
GSTIN: {customer_gstin}

{'='*80}
ITEMS:
"""
                    for idx, item in enumerate(st.session_state.invoice_items, 1):
                        invoice_text += f"{idx}. {item['Product']} - Qty: {item['Quantity']} - Rate: ₹{item['Rate']:,.2f} - GST: {item['GST Rate']}% - Total: ₹{item['Total']:,.2f}"
                    
                    invoice_text += f"""

{'='*80}
Subtotal:    ₹{subtotal:,.2f}
Total GST:   ₹{total_gst:,.2f}
GRAND TOTAL: ₹{grand_total:,.2f}
{'='*80}
"""
                
                st.download_button(
                    label="📥 Download Invoice (TXT)",
                    data=invoice_text,
                    file_name=f"invoice_{invoice_no}{datetime.now().strftime('%Y%m%d%H%M%S')}.txt",
                    mime="text/plain"
                )
                
                st.success("✅ Invoice ready for download!")
                st.balloons()

# Footer
st.sidebar.markdown("---")
st.sidebar.info('''💼 GST Management System v2.0

🚀 Built with Streamlit''')