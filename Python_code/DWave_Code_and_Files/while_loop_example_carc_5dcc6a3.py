import copy
from mpi4py import MPI

input_data = ['a','b','c','d','w','t','w','g','d','c','s','d','e','s','a','f','g','t','a','q','d','v','e','f','e','f','e']
input_data = ['a','b','c','d','e']
def divide_list_into_chunks(lst, num_chunks):
    avg_chunk_size = len(lst) // num_chunks
    remainder = len(lst) % num_chunks

    chunks = []
    start = 0
    for i in range(num_chunks):
        chunk_size = avg_chunk_size + 1 if i < remainder else avg_chunk_size
        chunk = lst[start:start + chunk_size] 
        #if chunk == []:
        #    continue
        #else:
        chunks.append(chunk)
        start += chunk_size

    return chunks

def process_chunk(chunk, rank):
    print('i am rank = ', rank, ', processing chunk ', chunk)
    #return [x for x in chunk if x in include_list]
    if chunk==[]:
        print('if: returning chunk = ', chunk)
        return chunk
    else:
        print('else: returning chunk = ', chunk[:-1])
        return chunk[:-1]

def process_data(input_data, rank, comm):
    data = None
    size = comm.Get_size()
    if rank == 0:
        data = divide_list_into_chunks(input_data, size)
        print('we will be scattering:', data)

    #include_list = ['a','d','f']
    #include_list = comm.bcast(include_list, root=0)
#    if len(data)==1:
#        newData = 
#    else:
    data = comm.scatter(data, root=0)
    data = process_chunk(data, rank)
    newData = comm.gather(data, root=0)
    print(' inside process_data, rank = ', rank, ' and newData = ', newData)

    final_list=[]
    if rank==0:
        for alist in newData:
            final_list.extend(alist)

        print('master:', final_list)
        return final_list, rank
    else: # if rank!=0:
        return data, rank

def main(input_data):
    processed_data = copy.deepcopy(input_data)

    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()

    break_flag = False
    while not break_flag:
 
        processed_data, rank = process_data(processed_data, rank, comm)
        if rank==0:
            # receive messages from all processes
            recv = comm.recv()
            if recv == True: # (if all processes report DONE),
                break_flag=True
        else: # if rank!=0:
            if processed_data==[]:
                # send message to root: DONE 
            else:
                # send message to root: NOT DONE
        
    print('finally finished, rank=',rank)
    return 

main(input_data)
