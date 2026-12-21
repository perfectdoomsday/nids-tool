# Create IAM user for deployment

#### with specific access

1. EC2 access : It is virtual machine

2. ECR: Elastic Container registry to save your docker image in aws


### Description: About the deployment

1. Build docker image of the source code

2. Push your docker image to ECR

3. Launch Your EC2 

4. Pull Your image from ECR in EC2

5. Launch your docker image in EC2

#### Policy:

1. AmazonEC2ContainerRegistryFullAccess

2. AmazonEC2FullAccess

# Create ECR repo to store/save docker image

- Save the URI

# Create EC2 machine (Ubuntu)

Open EC2 and Install docker in EC2 Machine:

```bash 
# optional

sudo apt-get update -y
sudo apt-get upgrade

# required

curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu
newgrp docker
```

# Configure EC2 as self-hosted runner:

setting> actions> runner> new self hosted runner> choose os> then run commands shown one by one in the ubuntu machine in AWS