#!/usr/bin/env python
# coding: utf-8

# In[74]:


import os
import numpy as np
import subprocess
import time


# In[79]:


def create_slurm(N,n,Partition,Constraint,Time,Dir):
    fname=Dir+'submit_N'+str(N)+'_n_'+str(n)+'_'+Partition+'_'+Constraint+'.sh'
    logfname='log_N'+str(N)+'_n'+str(n)+'_'+Partition+'_'+Constraint
    submit_file=open(fname,'w')

    Lines=[
        '#!/bin/sh -l \n',
        '\n',
        '#SBATCH --job-name="HyperBLTest" \n',
        '#SBATCH -p '+Partition+' \n',
        '#SBATCH -N '+str(N)+'\n',
        '#SBATCH -n '+str(n)+'\n',
        '#SBATCH -t '+Time +' \n',
        '#SBATCH --constraint='+Constraint+' \n',
        '#SBATCH --exclusive \n',
        '#SBATCH -A wjendrze_120 \n'
        '#SBATCH --qos hpcroot \n',
        '#SBATCH --reservation=root_27 \n',
        '\n',
        'SLURM_SUBMIT_DIR='+Dir+' \n',
        'export SLURM_SUBMIT_DIR \n'
        'cd $SLURM_SUBMIT_DIR \n',
        '\n',
        'echo The master node of this job is `hostname` \n',
        'echo The working directory is `echo $SLURM_SUBMIT_DIR` \n',
        'echo This job runs on the following nodes: \n',
        'echo "$SLURM_JOB_NODELIST" \n',
        'nprocs=$SLURM_NTASKS \n',
        '\n',
        'module purge \n',
        'module load usc gcc/8.3.0 openmpi/4.0.2 \n',
        'MY_NODEFILE="hostlist-job$SLURM_JOB_ID" # Name \n',
        'if [ "$SLURM_PROCID" == "0" ]; then srun hostname -f > $MY_NODEFILE # List all assigned cores \n',
        '\n',
        'mpirun --hostfile $MY_NODEFILE -n $nprocs streams_gcc8.3.0_ompi4.0.2_prod.exe > '+logfname+' 2>&1 \n',
        'rm $MY_NODEFILE # And clean-up \n',
        'fi']

    for i in range(len(Lines)):
        submit_file.write(Lines[i])
        
    submit_file.close()
        
    return


# In[80]:


def create_input(Px,Pz,Dir):
    input_file_org = open(MainDir+'input.dat','r')
    Lines          = input_file_org.readlines()
    Lines[31]      = '\t'+str(Px)+'\t'+str(Pz)+'\n'
    input_file_new = open(Dir+'input.dat','w')
    for i in range(len(Lines)):
            input_file_new.write(Lines[i])

    input_file_new.close()
    
    return


# In[96]:


#======= epyc-7513 ==================
HomeDir='/scratch2/irahbari/streams-epyc64/'
MainDir='/scratch2/irahbari/streams-epyc64/hyperBL_main/'
MainDir_str='"'+MainDir+'"'

N_list =[1  ,1  ,1  ,2   ,4   ,8   ,16   ,32   ,60  ]
n_list =[16 ,32 ,64 ,128 ,256 ,512 ,1024 ,2048 ,3840]
Px_list=[16 ,32 ,64 ,64  ,64  ,64  ,128  ,128  ,128 ]
Pz_list=[1  ,1  ,1  ,2   ,4   ,8   ,8    ,16   ,30  ]       

Partition='epyc-64'
Constraint='epyc-7513'
Time='00:15:00'

for i in range(len(N_list)):
    N =N_list [i]
    n =n_list [i]
    Px=Px_list[i]
    Pz=Pz_list[i]
    
    #new folder name + create
    folder_name=HomeDir+'Px'+str(Px)+'_Pz'+str(Pz)+'_N'+str(N)+'_n'+str(n)+'_'+Constraint+'/'
    os.system('mkdir '+folder_name)
    
    #copy from the main folder 
    os.system('cp -r '+MainDir+'database_bl.dat '+folder_name)
    os.system('cp -r '+MainDir+'streams_gcc8.3.0_ompi4.0.2_prod.exe '+folder_name)
    
    #create the input file
    create_input(Px,Pz,folder_name)
    
    #create the slurm file
    create_slurm(N,n,Partition,Constraint,Time,folder_name)


# In[96]:


#======= epyc-7542 ==================
HomeDir='/scratch2/irahbari/streams-epyc64/'
MainDir='/scratch2/irahbari/streams-epyc64/hyperBL_main/'
MainDir_str='"'+MainDir+'"'

N_list =[1  ,1  ,1  ,2   ,4   ,8   ,16   ,32   ]
n_list =[16 ,32 ,64 ,128 ,256 ,512 ,1024 ,2048 ]
Px_list=[16 ,32 ,64 ,64  ,64  ,64  ,128  ,128  ]
Pz_list=[1  ,1  ,1  ,2   ,4   ,8   ,8    ,16   ]       

Partition='epyc-64'
Constraint='epyc-7542'
Time='00:15:00'

for i in range(len(N_list)):
    N =N_list [i]
    n =n_list [i]
    Px=Px_list[i]
    Pz=Pz_list[i]
    
    #new folder name + create
    folder_name=HomeDir+'Px'+str(Px)+'_Pz'+str(Pz)+'_N'+str(N)+'_n'+str(n)+'_'+Constraint+'/'
    os.system('mkdir '+folder_name)
    
    #copy from the main folder 
    os.system('cp -r '+MainDir+'database_bl.dat '+folder_name)
    os.system('cp -r '+MainDir+'streams_gcc8.3.0_ompi4.0.2_prod.exe '+folder_name)
    
    #create the input file
    create_input(Px,Pz,folder_name)
    
    #create the slurm file
    create_slurm(N,n,Partition,Constraint,Time,folder_name)


# ## Move to CUDA 

# In[1]:


def create_slurm_cuda(N,tpn,GPU,Time,Dir):
    fname=Dir+'submit_N'+str(N)+'_n_'+str(tpn)+'_'+GPU+'.sh'
    logfname='log_N'+str(N)+'_n'+str(tpn)+'_'+GPU
    submit_file=open(fname,'w')
    
    Lines=[
        '#!/bin/sh -l \n',
        '\n',
        '#SBATCH --job-name="HyperBLTest_CUDA" \n',
        '#SBATCH -p gpu \n',
        '#SBATCH --gres=gpu:'+GPU+' \n',
        '#SBATCH -N '+str(N)+'\n',
        '#SBATCH --tasks-per-node '+str(tpn)+'\n',
        '#SBATCH -t '+Time +' \n',
        '#SBATCH --exclusive \n',
        '#SBATCH -A wjendrze_120 \n'
        '#SBATCH --qos hpcroot \n',
        '#SBATCH --reservation=root_27 \n'
        '\n',
        'module purge \n',
        'module load nvidia-hpc-sdk \n',
        'srun streams_cuda114.exe > '+logfname+' 2>&1 \n',
        'fi']

    for i in range(len(Lines)):
        submit_file.write(Lines[i])
        
    submit_file.close()
        
    return


# In[ ]:


#A100
MainDir='/scratch2/irahbari/streams-cuda/hyperBL_main/'
HomeDir='/scratch2/irahbari/streams-cuda/'

N_list   =[2  ,4  ,6  ,8  ,12]
tpn_list =[2  ,2  ,2  ,2  ,2 ]  
Px_list  =[4  ,8  ,4  ,8  ,8 ]
Pz_list  =[1  ,1  ,3  ,2  ,3 ]

Partition='gpu'
GPU='a100'
Time='00:45:00'

for i in range(len(N_list)):
    N   =N_list [i]
    tpn =tpn_list [i]
    Px  =Px_list[i]
    Pz  =Pz_list[i]
    
    #new folder name + create
    folder_name=HomeDir+'Px'+str(Px)+'_Pz'+str(Pz)+'_N'+str(N)+'_tpn'+str(tpn)+'_'+GPU+'/'
    os.system('mkdir '+folder_name)
    
    #copy from the main folder 
    os.system('cp -r '+MainDir+'database_bl.dat '+folder_name)
    os.system('cp -r '+MainDir+'streams_cuda114.exe '+folder_name)
    
    #create the input file
    create_input(Px,Pz,folder_name)
    
    #create the slurm file
    create_slurm_cuda(N,tpn,GPU,Time,folder_name)


# In[ ]:


#A40
MainDir='/scratch2/irahbari/streams-cuda/hyperBL_main/'
HomeDir='/scratch2/irahbari/streams-cuda/'

N_list   =[2  ,4  ,6  ,8  ,12]
tpn_list =[2  ,2  ,2  ,2  ,2 ]  
Px_list  =[4  ,8  ,4  ,8  ,8 ]
Pz_list  =[1  ,1  ,3  ,2  ,3 ]

Partition='gpu'
GPU='a40'
Time='00:45:00'

for i in range(len(N_list)):
    N   =N_list [i]
    tpn =tpn_list [i]
    Px  =Px_list[i]
    Pz  =Pz_list[i]
    
    #new folder name + create
    folder_name=HomeDir+'Px'+str(Px)+'_Pz'+str(Pz)+'_N'+str(N)+'_tpn'+str(tpn)+'_'+GPU+'/'
    os.system('mkdir '+folder_name)
    
    #copy from the main folder 
    os.system('cp -r '+MainDir+'database_bl.dat '+folder_name)
    os.system('cp -r '+MainDir+'streams_cuda114.exe '+folder_name)
    
    #create the input file
    create_input(Px,Pz,folder_name)
    
    #create the slurm file
    create_slurm_cuda(N,tpn,GPU,Time,folder_name)


# In[ ]:


#V100
MainDir='/scratch2/irahbari/streams-cuda/hyperBL_main/'
HomeDir='/scratch2/irahbari/streams-cuda/'

N_list   =[4  ,6  ,8  ,12 ,16,24]
tpn_list =[2  ,2  ,2  ,2  ,2 ,2 ]  
Px_list  =[8  ,4  ,8  ,8  ,8 ,16]
Pz_list  =[1  ,3  ,2  ,3  ,4 ,3 ]    

Partition='gpu'
GPU='v100'
Time='00:45:00'

for i in range(len(N_list)):
    N   =N_list [i]
    tpn =tpn_list [i]
    Px  =Px_list[i]
    Pz  =Pz_list[i]
    
    #new folder name + create
    folder_name=HomeDir+'Px'+str(Px)+'_Pz'+str(Pz)+'_N'+str(N)+'_tpn'+str(tpn)+'_'+GPU+'/'
    os.system('mkdir '+folder_name)
    
    #copy from the main folder 
    os.system('cp -r '+MainDir+'database_bl.dat '+folder_name)
    os.system('cp -r '+MainDir+'streams_cuda114.exe '+folder_name)
    
    #create the input file
    create_input(Px,Pz,folder_name)
    
    #create the slurm file
    create_slurm_cuda(N,tpn,GPU,Time,folder_name)


# In[ ]:


#P100
MainDir='/scratch2/irahbari/streams-cuda/hyperBL_main/'
HomeDir='/scratch2/irahbari/streams-cuda/'

N_list   =[4  ,6  ,8  ,12 ,16,24,32]
tpn_list =[2  ,2  ,2  ,2  ,2 ,2 ,2 ]  
Px_list  =[8  ,4  ,8  ,8  ,8 ,16,16]
Pz_list  =[1  ,3  ,2  ,3  ,4 ,3 ,4 ]  

Partition='gpu'
GPU='p100'
Time='00:45:00'

for i in range(len(N_list)):
    N   =N_list [i]
    tpn =tpn_list [i]
    Px  =Px_list[i]
    Pz  =Pz_list[i]
    
    #new folder name + create
    folder_name=HomeDir+'Px'+str(Px)+'_Pz'+str(Pz)+'_N'+str(N)+'_tpn'+str(tpn)+'_'+GPU+'/'
    os.system('mkdir '+folder_name)
    
    #copy from the main folder 
    os.system('cp -r '+MainDir+'database_bl.dat '+folder_name)
    os.system('cp -r '+MainDir+'streams_cuda114.exe '+folder_name)
    
    #create the input file
    create_input(Px,Pz,folder_name)
    
    #create the slurm file
    create_slurm_cuda(N,tpn,GPU,Time,folder_name)


# In[2]:


#os.chdir(HomeDir)
#list_of_folders=os.listdir()
#list_of_folders.remove('hyperBL_main')
#
#for i in range(len(list_of_folders)):
#    os.chdir(HomeDir+list_of_folders[i])
#    os.system('sbatch submit*')
#    time.sleep(20)


# In[ ]:




