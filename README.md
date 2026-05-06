# TenderShield AI 🛡️

**Explainable Eligibility Analysis for Government Procurement**

TenderShield AI is a powerful, multi-modal platform designed to streamline and secure the government tender evaluation process. It uses advanced LLMs (Groq + Llama 3.3/4) and a deterministic Procurement Memory Engine to extract eligibility rules from tender documents and verify bidder submissions with high precision and full auditability.

---

## 🚀 Key Features

- **Multi-Modal Document Parsing**: Handles PDF, DOCX, XLSX, CSV, and Images (OCR via Vision LLMs).
- **Automated Rule Extraction**: Automatically extracts complex eligibility criteria (financial, technical, compliance) from tender PDFs.
- **Explainable Evaluation**: Provides detailed reasoning for every "Compliant", "Non-Compliant", or "Escalated Review" verdict.
- **Procurement Memory Engine**: Detects fraud, duplicate GST registrations, and recurring compliance issues across historical data.
- **Officer Audit Trail**: Allows procurement officers to review AI decisions and provide manual overrides with justifications.
- **Premium Dashboard**: A sleek, modern React interface for managing the entire tender lifecycle.

---

## 🛠️ Requirements & Tech Stack

### Backend (FastAPI)
- **Python 3.10+**
- **FastAPI**: Modern, high-performance web framework.
- **SQLAlchemy**: Database ORM (using SQLite by default).
- **Groq & Instructor**: For structured data extraction and vision-based OCR.
- **PyMuPDF & Python-Docx**: For document parsing.
- **Pandas**: For structured data handling (Excel/CSV).

### Frontend (React + Vite)
- **Node.js 18+**
- **React 19**: Modern UI library.
- **Vite**: Ultra-fast build tool.
- **Tailwind CSS**: For premium, responsive styling.
- **Lucide React**: For beautiful iconography.
- **Axios**: For API communication.

---

## ⚙️ Installation & Setup

### 1. Clone the Repository
```bash
git clone <repository-url>
cd AIForBharat-cursor-tendershield-gov-rebuild
```

### 2. Backend Setup
1. **Create a Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Configure Environment Variables**:
   Create a `.env` file in the root directory (or use the existing one) and add your keys:
   ```env
   GROQ_API_KEY=your_groq_api_key
   TENDERSHIELD_SECRET_KEY=your_secret_key
   TENDERSHIELD_BOOTSTRAP_PASSWORD=ChangeMe!123
   ```
4. **Run the Backend**:
   ```bash
   uvicorn app.main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000`.

### 3. Frontend Setup
1. **Navigate to the Frontend Directory**:
   ```bash
   cd frontend
   ```
2. **Install Dependencies**:
   ```bash
   npm install
   ```
3. **Run the Development Server**:
   ```bash
   npm run dev
   ```
   The frontend will be available at `http://localhost:5173`.

---

## 📖 Usage Guide

1. **Login**: Use the bootstrap accounts (e.g., `admin`, `officer`) with the password defined in your `.env`.
2. **Create Workspace**: Create a new Tender Workspace for a procurement project.
3. **Upload Tender**: Upload the tender document (PDF/Image). The AI will extract the eligibility criteria.
4. **Review Rules**: Approve or modify the extracted criteria.
5. **Evaluate Bidders**: Upload bidder submissions. The system will automatically check them against the rules and the Procurement Memory.
6. **Audit & Export**: Review the final report, handle anomalies, and export the audit trail.

---

## 🧪 Testing
Run the test suite using pytest:
```bash
pytest
```

---

## 🛡️ Security Note
The system uses JWT-based authentication. Ensure you change the `TENDERSHIELD_SECRET_KEY` and `TENDERSHIELD_BOOTSTRAP_PASSWORD` in your production environment.
