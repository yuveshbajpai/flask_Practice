# Flask Student Registration System – Azure CI/CD Automation

A Flask-based Student Registration System deployed on Microsoft Azure using Terraform, Jenkins, Docker, and Azure Container Registry (ACR).

This project demonstrates how to automate the application build, testing, containerization, and deployment process using a Jenkins CI/CD pipeline. The infrastructure is provisioned using Terraform, while Docker containers are used to run the Flask application and MongoDB database.

The main goal was to build a practical CI/CD workflow where a code change pushed to GitHub can be tested, packaged, and deployed to an Azure virtual machine with an automated health check.

## Project Overview

The application provides basic student management functionality:

- Add a new student.
- View registered students.
- Update student information.
- Delete student records.
- Check application and MongoDB health through a health endpoint.

The application is built using Python and Flask, with MongoDB as its database.

## Architecture

The project uses two Azure virtual machines in a private virtual network.

```mermaid
flowchart TD
    A[Developer] --> B[GitHub Repository]
    B --> C[Jenkins VM]
    C --> D[Run Python Tests]
    D --> E[Build Docker Image]
    E --> F[Azure Container Registry]
    F --> G[Private Application VM]
    G --> H[Flask Docker Container]
    H --> I[MongoDB Docker Container]
    H --> J[Health Check]
    J --> C
```

### Infrastructure Components

| Component | Purpose |
|---|---|
| Azure Resource Group | Holds project resources |
| Azure Virtual Network | Private network for the VMs |
| Jenkins VM | Runs the CI/CD pipeline |
| Application VM | Hosts the Flask application |
| Network Security Groups | Control inbound network access |
| Azure Container Registry | Stores application Docker images |
| Terraform | Provisions Azure infrastructure |
| Docker | Packages and runs application containers |
| MongoDB | Stores student records |
| GitHub | Source code management |

### Network Design

The Azure virtual network uses the `10.0.0.0/16` address space.

| Subnet | CIDR | Purpose |
|---|---|---|
| Jenkins Subnet | `10.0.1.0/24` | Jenkins server |
| Application Subnet | `10.0.2.0/24` | Flask application server |

The Application VM uses a private IP address and does not require a public IP address.

Access to the application for testing is provided through an SSH tunnel via the Jenkins VM.

## Technology Stack

| Category | Technologies |
|---|---|
| Application | Python, Flask |
| Database | MongoDB |
| Source Control | Git, GitHub |
| CI/CD | Jenkins |
| Infrastructure as Code | Terraform |
| Cloud Platform | Microsoft Azure |
| Containerization | Docker |
| Container Registry | Azure Container Registry |
| Operating System | Ubuntu Linux |
| Testing | Pytest |
| Remote Deployment | SSH |
| Authentication | Azure Managed Identity, Jenkins Credentials |

## Repository Structure

```text
flask_Practice/
│
├── app.py
├── test_app.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .env.example
├── Jenkinsfile
├── README.md
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── add_student.html
│   └── update_student.html
│
└── terraform/
    ├── providers.tf
    ├── variables.tf
    ├── main.tf
    ├── outputs.tf
    ├── networking.tf
    ├── security.tf
    ├── jenkins-vm.tf
    ├── app-vm.tf
    └── acr.tf
```

## Application Setup

### 1. Clone the repository

```bash
git clone https://github.com/yuveshbajpai/flask_Practice.git

cd flask_Practice
```

### 2. Create a Python virtual environment

```bash
python3 -m venv venv

source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file using the example configuration:

```bash
cp .env.example .env
```

Update the values according to your MongoDB configuration:

```env
MONGO_URI=mongodb://localhost:27017/student_db
SECRET_KEY=your-secure-secret-key
```

Do not commit `.env` or production credentials to GitHub.

### 5. Run the application

```bash
python app.py
```

The application will be available at:

```text
http://localhost:5000
```

Health endpoint:

```text
http://localhost:5000/health
```

## Docker Setup

Build the application image:

```bash
docker build -t flask-student-app .
```

Run MongoDB:

```bash
docker network create flask-network

docker run -d \
  --name flask-mongodb \
  --network flask-network \
  -v flask-mongodb-data:/data/db \
  mongo:7
```

Run the Flask container:

```bash
docker run -d \
  --name flask-student-app \
  --network flask-network \
  -p 5000:5000 \
  -e MONGO_URI=mongodb://flask-mongodb:27017/student_db \
  -e SECRET_KEY=your-secure-secret-key \
  flask-student-app
```

Check running containers:

```bash
docker ps
```

Check application logs:

```bash
docker logs flask-student-app
```

## Infrastructure Provisioning with Terraform

Terraform is used to provision the Azure infrastructure.

The infrastructure includes:

- Resource group and virtual network.
- Jenkins and application subnets.
- Network security groups and security rules.
- Jenkins virtual machine.
- Application virtual machine.
- Azure Container Registry.
- Managed identities and registry permissions.

### Provisioning steps

Navigate to the Terraform directory:

```bash
cd terraform
```

Initialize Terraform:

```bash
terraform init
```

Validate the configuration:

```bash
terraform validate
```

Review the infrastructure plan:

```bash
terraform plan
```

Apply the configuration:

```bash
terraform apply
```

Review the outputs after deployment:

```bash
terraform output
```

The actual `terraform.tfvars` file and Terraform state files should remain outside Git.

## Jenkins CI/CD Pipeline

The Jenkins pipeline is defined in the `Jenkinsfile` at the root of the repository.

The pipeline automates the following stages:

### 1. Checkout

Jenkins checks out the latest source code from the GitHub repository.

A short Git commit SHA is used as the Docker image tag.

### 2. Install Dependencies and Test

Jenkins creates a Python virtual environment, installs project dependencies, and runs the automated tests using Pytest.

A temporary MongoDB Docker container is started specifically for CI testing and removed after the tests finish.

```bash
pytest -v
```

### 3. Build Docker Image

After successful tests, Jenkins builds the Flask Docker image.

The image is tagged using the Git commit SHA and the `latest` tag.

### 4. Push Image to Azure Container Registry

Jenkins authenticates to Azure using its system-assigned managed identity and pushes the Docker image to ACR.

Example image:

```text
flaskcicdregistry.azurecr.io/flask-student-app:<commit-sha>
```

### 5. Deploy to Application VM

Jenkins connects to the private Application VM using SSH.

The pipeline:

- Retrieves a temporary ACR access token.
- Authenticates to ACR on the Application VM.
- Pulls the newly built Docker image.
- Replaces the existing Flask container.
- Starts the new container with the required environment variables.
- Connects Flask to MongoDB through a private Docker network.

MongoDB runs separately with a persistent Docker volume.

### 6. Verify Health

After deployment, Jenkins checks the Flask health endpoint remotely.

```bash
curl -fsS http://localhost:5000/health
```

Expected response:

```json
{
  "status": "UP",
  "mongodb": "Connected"
}
```

If the health check fails, the pipeline reports a deployment failure.

## Jenkins Configuration

The Jenkins server requires the following configuration:

### Required plugins

- Git
- Pipeline
- GitHub
- Credentials Binding
- SSH Agent

### Jenkins credentials

| Credential ID | Type | Purpose |
|---|---|---|
| `flask-app-ssh` | SSH Username with private key | Connect to Application VM |
| `flask-secret-key` | Secret text | Flask application secret |

Azure access is provided through the Jenkins VM's managed identity.

### Pipeline job configuration

Create a Jenkins Pipeline job with:

| Setting | Value |
|---|---|
| Definition | Pipeline script from SCM |
| SCM | Git |
| Repository URL | `https://github.com/yuveshbajpai/flask_Practice.git` |
| Branch | `*/main` |
| Script Path | `Jenkinsfile` |

## Testing

The application includes automated tests for its main functionality.

| Test | Description |
|---|---|
| Home Page | Checks that the homepage loads |
| Health Check | Checks application and MongoDB connectivity |
| Add Student | Tests student creation |
| Update Student | Tests updating student information |
| Delete Student | Tests student deletion |

Run the tests locally:

```bash
pytest -v
```

The Jenkins pipeline also runs these tests before building and deploying the Docker image.

## Application Access

The Application VM is deployed without a public IP address.

For local access through the Jenkins VM, create an SSH tunnel:

```bash
ssh -i ~/.ssh/jenkins_azure \
  -o IdentitiesOnly=yes \
  -N \
  -L 5001:10.0.2.4:5000 \
  azureadmin@<JENKINS_PUBLIC_IP>
```

Keep the SSH session open and visit:

```text
http://localhost:5001
```

Health endpoint:

```text
http://localhost:5001/health
```

Replace `<JENKINS_PUBLIC_IP>` with the public IP assigned to your Jenkins VM.

## Security Considerations

Security was considered throughout the infrastructure and deployment setup.

- Azure Managed Identity is used for Jenkins access to Azure resources.
- ACR permissions are assigned using Azure RBAC.
- The Application VM is deployed without a public IP.
- SSH access is restricted using network security rules.
- Jenkins credentials store the SSH private key and Flask secret.
- ACR access tokens are retrieved when required rather than stored in the repository.
- Environment files and Terraform state files are excluded from Git.
- MongoDB data is stored in a persistent Docker volume.

**Production improvement:** The current MongoDB container is intended for this learning project. A production deployment should additionally configure MongoDB authentication, encrypted backups, restricted database access, monitoring, and a managed database or highly available database architecture.

## Troubleshooting

### Jenkins cannot create a Python virtual environment

Install the required package on the Jenkins VM:

```bash
sudo apt update
sudo apt install -y python3-venv
```

### Flask reports that MONGO_URI is missing

Verify that the environment variable is passed to the Flask container:

```bash
docker inspect flask-student-app
```

Check the application logs:

```bash
sudo docker logs flask-student-app
```

### Application health check fails

Check both containers:

```bash
sudo docker ps -a
```

Inspect Flask logs:

```bash
sudo docker logs flask-student-app
```

Inspect MongoDB logs:

```bash
sudo docker logs flask-mongodb
```

Verify that both containers are connected to the same Docker network:

```bash
sudo docker network inspect flask-network
```

### SSH tunnel cannot bind to port 5000

Use another local port, such as 5001:

```bash
ssh -i ~/.ssh/jenkins_azure \
  -N \
  -L 5001:10.0.2.4:5000 \
  azureadmin@<JENKINS_PUBLIC_IP>
```

## What I Learned

Building this project provided practical experience with:

- Provisioning Azure infrastructure using Terraform.
- Configuring virtual networks, subnets, and NSGs.
- Installing and configuring Jenkins on Ubuntu.
- Building CI/CD pipelines using Jenkins declarative syntax.
- Integrating GitHub with Jenkins.
- Building and publishing Docker images to Azure Container Registry.
- Using Azure Managed Identity and RBAC.
- Deploying containers to a private Azure VM over SSH.
- Running MongoDB with persistent Docker storage.
- Writing automated tests with Pytest.
- Troubleshooting deployment failures and validating application health.

## Future Improvements

Some areas that could be extended further:

- Add automated email notifications for successful and failed builds.
- Implement safer deployment rollback if a new container fails its health check.
- Add monitoring and centralized logging.
- Configure MongoDB authentication and automated backups.
- Introduce HTTPS through a reverse proxy.
- Move Terraform state to Azure Blob Storage with state locking.
- Add vulnerability scanning to the Docker build pipeline.