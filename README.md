# Bus Reservation System (DevOps project)

Book and cancel bus seats. Deployed automatically on AWS.

## The idea in plain English
| Tool | Analogy | Job here |
|---|---|---|
| Terraform | Building the bus depot | Creates the EC2 server and firewall |
| Ansible | Fitting out the depot | Installs Docker, Jenkins, Kubernetes |
| Docker | A sealed tiffin box | Packs the app with everything it needs |
| Jenkins | The dispatcher | On each code change: build, test, push, deploy |
| Kubernetes | The depot manager | Keeps the app running, restarts it if it fails |

Flow: git push -> Jenkins -> Docker image -> Docker Hub -> Kubernetes -> browser

## Before you start
- AWS account, Terraform, AWS CLI (`aws configure`)
- Ansible (on Windows use WSL or a Linux VM; run all steps there)
- GitHub account, Docker Hub account and access token
- SSH key: `ssh-keygen -t rsa -b 4096` (skip if ~/.ssh/id_rsa exists)

**Cost:** t3.medium may not be free. Check your AWS plan and run `terraform destroy` when done.

## Step 1: Push the code to GitHub
Edit `Jenkinsfile` and set your Docker Hub username. Then push this folder to a new repo.

## Step 2: Create the server
    cd terraform
    terraform init
    terraform apply -var "my_ip=$(curl -4 -s ifconfig.me)/32"
Note the `public_ip` output.

## Step 3: Configure the server
    cd ../ansible
    cp inventory.ini.example inventory.ini    # put the public IP inside
    ansible-playbook -i inventory.ini playbook.yml
Copy the Jenkins password printed at the end.

## Step 4: Set up Jenkins (http://PUBLIC_IP:8080)
1. Paste the password, choose "Install suggested plugins", create a user.
2. Manage Jenkins -> Credentials -> add "Username with password": your Docker Hub
   username and token, ID `dockerhub`.
3. New Item -> Pipeline -> "Pipeline script from SCM" -> Git -> your repo URL,
   branch `*/main`, script path `Jenkinsfile`.
4. Click **Build Now**. Later pushes are picked up within about 2 minutes.

## Step 5: Open the app
http://PUBLIC_IP:30080

## Check Kubernetes (after SSH into the server)
    sudo k3s kubectl get pods,svc
    sudo k3s kubectl logs deployment/bus-app

## If something fails
- Docker "permission denied": `sudo systemctl restart jenkins`
- Pod shows ImagePullBackOff: make the Docker Hub repo public
- Page will not load: your IP changed, run `terraform apply` again

## Interview points
- Why one replica? SQLite is a single file. To scale, move to MySQL (AWS RDS).
- Why k3s? It is a lightweight Kubernetes that fits on one small server.
- Limits: no login and no HTTPS; anyone can cancel a booking. This is a demo.
