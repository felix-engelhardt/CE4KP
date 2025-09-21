#!/usr/bin/bash

# Logging
#SBATCH --job-name=CE4IP
#SBATCH --output=CE4IP_Output-%j.txt
#SBATCH --error=CE4IP_Error-%j.log

# Parameters
#SBATCH --cpus-per-task=1
#SBATCH --time=10:30:00
#SBATCH --mem-per-cpu=2540
#SBATCH --mail-type=ALL
#SBATCH --mail-user=engelhardt@combi.rwth-aachen.de
#SBATCH --partition=c23ms

module load "GCCcore/13.3.0"
module load "Gurobi/12.0.0"

instance_type="$1" # uncorrelated or strongly_correlated
instance_size="$2" # 50,100,200,500
favoured_space="$3" # p,n,c or a combination thereof
mutable_space="$4" # between 0 and 1
instance_index="$5" # index of the instance in the list of instances
cf_type="$6" # strong or weak

log_prefix="CE4IP_${instance_type}-${instance_size}-${favoured_space}-${mutable_space}-${instance_index}-${cf_type}"

# Create output directory if it does not exist.
mkdir -p "results/"
mkdir -p "results/logs"

# Load libaries
python3 -m pip install --user numpy
python3 -m pip install --user matplotlib

#Run code
python3 main.py ${instance_type} ${instance_size} ${favoured_space} ${mutable_space} ${instance_index} ${cf_type}
