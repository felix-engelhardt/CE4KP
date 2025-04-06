#!/usr/bin/bash
#
#SBATCH --job-name=CE4KP
#SBATCH --output=results/logs/CE4KP_Output-%j.txt
#
#SBATCH --cpus-per-task=1
#SBATCH --time=2:10:00
#SBATCH --mem-per-cpu=3900
#SBATCH --mail-type=ALL
#SBATCH --mail-user=engelhardt@combi.rwth-aachen.de
#SBATCH --partition=c23mm

module --ignore_cache load "GCCcore/.12.3.0"
module --ignore_cache load "GCCcore/.13.2.0"
module --ignore_cache load "Gurobi/11.0.0"
 
instance_type="$1" # uncorrelated or strongly_correlated
instance_size="$2" # 50,100,200,500
cf_type="$3" # default, relative or rhs
favoured_space="$4" # p,n,c or a combination thereof
mutable_space="$5" # between 0 and 1
instance_index="$6" # index of the instance in the list of instances

# Create output directory if it does not exist. 
mkdir -p "results/"
mkdir -p "results/logs"
 
#Run code
python3 main.py ${instance_type} ${instance_size} 1000 ${cf_type} ${favoured_space} ${mutable_space} ${instance_index}