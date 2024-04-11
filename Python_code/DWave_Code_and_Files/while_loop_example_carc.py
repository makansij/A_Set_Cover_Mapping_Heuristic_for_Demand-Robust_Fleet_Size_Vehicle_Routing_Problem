import copy
from mpi4py import MPI

input_data = ['a','b','c','d','w','t','w','g','d','c','s','d','e','s','a','f','g','t','a','q','d','v','e','f','e','f','e']
input_data = ['a','b','c', 'd', 'e']
def divide_list_into_chunks(lst, num_chunks):
    avg_chunk_size = len(lst) // num_chunks
    remainder = len(lst) % num_chunks

    chunks = []
    start = 0
    for i in range(num_chunks):
        chunk_size = avg_chunk_size + 1 if i < remainder else avg_chunk_size
        chunks.append(lst[start:start + chunk_size])
        start += chunk_size

    return chunks

def process_chunk(chunk, rank):
    print('i am rank = ', rank, ', processing chunk ', chunk)
    #return [x for x in chunk if x in include_list]
    if chunk==[]:
        return chunk
    else:
        return chunk[:-1]

def process_data(input_data, rank, comm):
    data = None
    size = comm.Get_size()

    if rank == 0:
#        if input_data==[]:
#            new_list=[['0']*size]
#        else:
#            data = divide_list_into_chunks(input_data, size)
  
        data = divide_list_into_chunks(input_data, size)
        data = list(map(lambda x: ['1'] if x==[] else x, data))
        print('we will be scattering:', data)

    #include_list = ['a','d','f']
    #include_list = comm.bcast(include_list, root=0)
    #print('rank = ', rank, ' and include_list is ', include_list)
    data = comm.scatter(data, root=0)
    data = process_chunk(data, rank)
    newData = comm.gather(data, root=0) 
       
    # newData = [[<proc 1 results>],[<proc 2 results>]]
    # final_list = [<proc 1 results>,<proc 2 results>]]
    final_list=[]
    if rank==0:
        for alist in newData:
            final_list.extend(alist)
    
        print('master:',final_list)
        return final_list
    else: #if rank!=0:
        # case 1):  we're still processing:  we return data
        # case 2):  zombie mode:             we return ['0']
        if data==[] and <not all done>:
            return ['0']
        # case 3):  we terminate:            we return []
        return data

def main(input_data):
    final_data = copy.deepcopy(input_data)
    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()

    while final_data!=[]:
        processed_data = process_data(final_data, rank, comm)
        final_data = processed_data

    print('finally finished, rank=',rank)
    return 

main(input_data)
