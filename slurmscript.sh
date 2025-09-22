#!/bin/bash

### This is all paramter combinations being tested
declare -a instance_types=("uncorrelated" "strongly_correlated")
declare -a indices=(0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19)

size="$1"
favoured_space="$2"
mutable_space="$3"
strong="$4"

### For all instances
for instance_type in "${instance_types[@]}";
do
    for instance_index in "${indices[@]}";
    do
        ### Submit the job to SLURM
        echo "Submitting job for instance type: $instance_type, size: $size,favoured_space: $favoured_space, mutable_space: $mutable_space index: $instance_index"
        sbatch --log_prefix="CE4IP_${instance_type}-${size}-${favoured_space}-${cf_type}" jobscript.sh $instance_type $size $favoured_space $mutable_space $instance_index $strong
    done
done