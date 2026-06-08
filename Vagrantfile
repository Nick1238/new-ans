# -*- mode: ruby -*-
# vi: set ft=ruby :

Vagrant.configure("2") do |config|
  config.vm.box = ENV.fetch("VAGRANT_BOX", "bento/ubuntu-24.04")

  public_key_path = File.expand_path("~/.ssh/id_ed25519.pub")
  ssh_provisioner = nil

  if File.exist?(public_key_path)
    public_ssh = File.read(public_key_path).strip
    ssh_provisioner = <<-SHELL
      install -d -m 700 /home/vagrant/.ssh
      grep -qxF '#{public_ssh}' /home/vagrant/.ssh/authorized_keys || echo '#{public_ssh}' >> /home/vagrant/.ssh/authorized_keys
      chown -R vagrant:vagrant /home/vagrant/.ssh
      chmod 600 /home/vagrant/.ssh/authorized_keys
    SHELL
  end

  config.vm.define "default", primary: true do |primary|
    primary.vm.hostname = "new-ans-local"
    primary.vm.network "private_network", ip: "192.168.33.10"
    primary.vm.network "forwarded_port", guest: 80, host: 8088, auto_correct: true
    primary.vm.network "forwarded_port", guest: 8000, host: 8000, auto_correct: true

    primary.vm.provider "virtualbox" do |vb|
      vb.name = "new-ans-local"
      vb.memory = "4096"
      vb.cpus = 2

      vb.customize ["modifyvm", :id, "--ioapic", "on"]
      vb.customize ["modifyvm", :id, "--nic1", "nat"]
      vb.customize ["modifyvm", :id, "--cableconnected1", "on"]
    end

    primary.vm.provision "shell", inline: ssh_provisioner if ssh_provisioner
  end

  config.vm.define "secondary" do |secondary|
    secondary.vm.hostname = "new-ans-secondary"
    secondary.vm.network "private_network", ip: "192.168.33.11"
    secondary.vm.network "forwarded_port", guest: 80, host: 8089, auto_correct: true
    secondary.vm.network "forwarded_port", guest: 443, host: 8449, auto_correct: true

    secondary.vm.provider "virtualbox" do |vb|
      vb.name = "new-ans-secondary"
      vb.memory = "2048"
      vb.cpus = 1

      vb.customize ["modifyvm", :id, "--nic1", "nat"]
      vb.customize ["modifyvm", :id, "--cableconnected1", "on"]
    end

    secondary.vm.provision "shell", inline: ssh_provisioner if ssh_provisioner
  end
end
