# -*- mode: ruby -*-
# vi: set ft=ruby :

Vagrant.configure("2") do |config|
  config.vm.box = ENV.fetch("VAGRANT_BOX", "bento/ubuntu-24.04")
  config.vm.hostname = "new-ans-local"

  config.vm.network "private_network", ip: "192.168.33.10"
  config.vm.network "forwarded_port", guest: 80, host: 8088, auto_correct: true
  config.vm.network "forwarded_port", guest: 8000, host: 8000, auto_correct: true

  config.vm.provider "virtualbox" do |vb|
    vb.name = "new-ans-local"
    vb.memory = "4096"
    vb.cpus = 2

    vb.customize ["modifyvm", :id, "--ioapic", "on"]
    vb.customize ["modifyvm", :id, "--nic1", "nat"]
    vb.customize ["modifyvm", :id, "--cableconnected1", "on"]
  end

  public_key_path = File.expand_path("~/.ssh/id_ed25519.pub")
  if File.exist?(public_key_path)
    public_ssh = File.read(public_key_path).strip
    config.vm.provision "shell", inline: <<-SHELL
      install -d -m 700 /home/vagrant/.ssh
      grep -qxF '#{public_ssh}' /home/vagrant/.ssh/authorized_keys || echo '#{public_ssh}' >> /home/vagrant/.ssh/authorized_keys
      chown -R vagrant:vagrant /home/vagrant/.ssh
      chmod 600 /home/vagrant/.ssh/authorized_keys
    SHELL
  end
end
